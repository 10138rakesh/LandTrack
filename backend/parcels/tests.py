from accounts.testutils import BaseTestCase, square
from parcels.forms import ParcelForm
from parcels.validators import validate_polygon
from django.core.exceptions import ValidationError
import json


def payload(**over):
    data = {"survey_number": "N/99", "district": None, "village": "Testville", "owner_name": "Zed",
            "area_acres": "3.5", "land_type": "RESIDENTIAL", "geometry": square(73.9)}
    data.update(over)
    return data


class GeometryValidatorTests(BaseTestCase):
    def test_valid_polygon(self):
        validate_polygon(square())

    def test_rejections(self):
        bad = [
            {"type": "Point", "coordinates": [0, 0]},
            {"type": "Polygon", "coordinates": []},
            {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1]]]},
            {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1]]]},  # not closed
            {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 95], [0, 1], [0, 0]]]},  # lat out of range
            {"type": "Polygon", "coordinates": [[["a", 0], [1, 0], [1, 1], [0, 1], ["a", 0]]]},
            "not-a-dict",
        ]
        for geometry in bad:
            with self.subTest(geometry=geometry), self.assertRaises(ValidationError):
                validate_polygon(geometry)


class ParcelFormTests(BaseTestCase):
    def form(self, user=None, **over):
        data = {"survey_number": "N/50", "district": self.north.pk, "village": "V", "owner_name": "O",
                "area_acres": "2.5", "land_type": "OTHER", "geometry": json.dumps(square(73.95))}
        data.update(over)
        return ParcelForm(data, user=user or self.citizen)

    def test_valid(self):
        self.assertTrue(self.form().is_valid())

    def test_citizen_cannot_set_verification_status(self):
        self.assertNotIn("verification_status", self.form().fields)
        self.assertIn("verification_status", self.form(user=self.officer).fields)

    def test_required_fields(self):
        form = self.form(village="", owner_name="")
        self.assertFalse(form.is_valid())
        self.assertIn("village", form.errors)

    def test_area_must_be_positive(self):
        for value in ("0", "-3"):
            self.assertIn("area_acres", self.form(area_acres=value).errors)

    def test_invalid_land_type(self):
        self.assertIn("land_type", self.form(land_type="SWAMP").errors)

    def test_duplicate_survey_number_in_district(self):
        form = self.form(survey_number="N/1")
        self.assertFalse(form.is_valid())
        self.assertIn("already exists", " ".join(form.non_field_errors()))

    def test_bad_geojson(self):
        self.assertIn("geometry", self.form(geometry="{not json").errors)
        self.assertIn("geometry", self.form(geometry=json.dumps({"type": "Polygon", "coordinates": [[[0, 0]]]})).errors)

    def test_officer_limited_to_own_district(self):
        form = self.form(user=self.officer, district=self.south.pk)
        self.assertIn("district", form.errors)


class ParcelApiTests(BaseTestCase):
    def test_list_scoped_by_role(self):
        self.assertEqual(self.api(self.admin).get("/api/parcels/").data["count"], 3)
        self.assertEqual({p["survey_number"] for p in self.api(self.officer).get("/api/parcels/").data["results"]}, {"N/1", "N/2"})
        self.assertEqual([p["survey_number"] for p in self.api(self.citizen).get("/api/parcels/").data["results"]], ["N/1"])

    def test_search_and_filters(self):
        api = self.api(self.admin)
        self.assertEqual(api.get("/api/parcels/?search=S/1").data["count"], 1)
        self.assertEqual(api.get(f"/api/parcels/?search={self.parcel.parcel_code}").data["count"], 1)
        self.assertEqual(api.get("/api/parcels/?district=SOUTH").data["count"], 1)
        self.assertEqual(api.get(f"/api/parcels/?district={self.north.pk}&land_type=agricultural").data["count"], 2)
        self.assertEqual(api.get("/api/parcels/?status=VERIFIED").data["count"], 0)

    def test_citizen_creates_own_unverified_parcel(self):
        res = self.api(self.citizen).post("/api/parcels/", payload(district=self.north.pk, verification_status="VERIFIED"))
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.data["verification_status"], "UNVERIFIED")
        self.assertEqual(res.data["owner_user"], self.citizen.pk)
        self.assertTrue(res.data["parcel_code"].startswith("NORTH-"))

    def test_validation_errors_use_envelope(self):
        res = self.api(self.citizen).post("/api/parcels/", payload(district=self.north.pk, area_acres="-1", geometry={"type": "Point"}))
        self.assertEqual(res.status_code, 400)
        details = res.json()["error"]["details"]
        self.assertIn("area_acres", details)
        self.assertIn("geometry", details)

    def test_duplicate_survey_number_rejected(self):
        res = self.api(self.admin).post("/api/parcels/", payload(district=self.north.pk, survey_number="N/1"))
        self.assertEqual(res.status_code, 400)
        self.assertIn("survey_number", res.json()["error"]["details"])

    def test_officer_cannot_create_in_other_district(self):
        res = self.api(self.officer).post("/api/parcels/", payload(district=self.south.pk))
        self.assertEqual(res.status_code, 400)

    def test_officer_verifies_parcel_citizen_cannot(self):
        url = f"/api/parcels/{self.parcel.pk}/"
        self.assertEqual(self.api(self.officer).patch(url, {"verification_status": "VERIFIED"}).status_code, 200)
        self.parcel.refresh_from_db()
        self.assertEqual(self.parcel.verification_status, "VERIFIED")
        # once verified the citizen can no longer edit
        self.assertEqual(self.api(self.citizen).patch(url, {"village": "X"}).status_code, 403)

    def test_citizen_cannot_see_or_edit_others(self):
        url = f"/api/parcels/{self.parcel2.pk}/"
        self.assertEqual(self.api(self.citizen).get(url).status_code, 404)
        self.assertEqual(self.api(self.citizen).patch(url, {"village": "X"}).status_code, 404)

    def test_officer_cannot_touch_other_district(self):
        url = f"/api/parcels/{self.south_parcel.pk}/"
        self.assertEqual(self.api(self.officer).get(url).status_code, 404)

    def test_delete_rules(self):
        self.assertEqual(self.api(self.admin).delete(f"/api/parcels/{self.parcel.pk}/").status_code, 400)  # has a case
        self.assertEqual(self.api(self.admin).delete(f"/api/parcels/{self.south_parcel.pk}/").status_code, 204)
        self.assertEqual(self.api(self.citizen).delete(f"/api/parcels/{self.parcel2.pk}/").status_code, 404)

    def test_districts_admin_only_writes(self):
        self.assertEqual(self.api(self.citizen).get("/api/districts/").status_code, 200)
        self.assertEqual(self.api(self.officer).post("/api/districts/", {"name": "E", "code": "E"}).status_code, 403)
        res = self.api(self.admin).post("/api/districts/", {"name": "East", "code": "east"})
        self.assertEqual((res.status_code, res.data["code"]), (201, "EAST"))
        self.assertEqual(self.api(self.admin).patch(f"/api/districts/{res.data['id']}/", {"name": "Eastern"}).status_code, 200)
        self.assertEqual(self.api(self.admin).delete(f"/api/districts/{res.data['id']}/").status_code, 204)
        self.assertEqual(self.api(self.admin).delete(f"/api/districts/{self.north.pk}/").status_code, 400)
