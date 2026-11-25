from django.db import IntegrityError, transaction
from django.core.exceptions import ValidationError

from accounts.testutils import BaseTestCase, square
from acquisitions.models import AcquisitionCase, StatusHistory
from districts.models import District
from parcels.models import LandParcel


class ModelTests(BaseTestCase):
    def test_profile_created_with_user(self):
        self.assertEqual(self.officer.profile.district, self.north)

    def test_parcel_code_generated_from_district(self):
        self.assertEqual(self.parcel.parcel_code, f"NORTH-{self.parcel.pk:05d}")

    def test_foreign_key_relationships(self):
        self.assertIn(self.parcel, self.north.parcels.all())
        self.assertEqual(self.case.project.district, self.north)
        self.assertEqual(self.project.cases.first().parcel, self.parcel)
        self.assertEqual(self.citizen.owned_parcels.get(), self.parcel)

    def test_survey_number_unique_within_district_only(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_parcel("N/1", self.north, self.citizen, lon=73.9)
        self.make_parcel("N/1", self.south, None, lon=74.9)  # same number, other district: allowed

    def test_parcel_unique_within_project(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            AcquisitionCase.objects.create(project=self.project, parcel=self.parcel, created_by=self.officer)

    def test_district_code_normalised_and_unique(self):
        d = District.objects.create(name="East", code="east-1")
        self.assertEqual(d.code, "EAST-1")
        with self.assertRaises(IntegrityError), transaction.atomic():
            District.objects.create(name="East 2", code="EAST-1")

    def test_invalid_geometry_fails_full_clean(self):
        self.parcel.geometry = {"type": "Point", "coordinates": [1, 2]}
        with self.assertRaises(ValidationError):
            self.parcel.full_clean()

    def test_initial_history_and_status_change_records_history(self):
        self.assertEqual(self.case.history.count(), 1)
        first = self.case.history.get()
        self.assertIsNone(first.previous_status)
        self.assertEqual(first.new_status, "SUBMITTED")
        entry = self.case.change_status("UNDER_REVIEW", self.officer, "Looking now")
        self.assertEqual((entry.previous_status, entry.new_status, entry.changed_by), ("SUBMITTED", "UNDER_REVIEW", self.officer))
        self.assertIsNone(self.case.change_status("UNDER_REVIEW", self.officer))  # no-op: no duplicate row
        self.assertEqual(StatusHistory.objects.filter(case=self.case).count(), 2)

    def test_orm_crud_roundtrip(self):
        d = District.objects.create(name="Tmp", code="TMP")
        d.name = "Tmp2"
        d.save()
        self.assertEqual(District.objects.get(code="TMP").name, "Tmp2")
        d.delete()
        self.assertFalse(District.objects.filter(code="TMP").exists())
