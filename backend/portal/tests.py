import json

from django.contrib.messages import get_messages
from django.test import Client
from django.urls import resolve, reverse

from accounts.testutils import PASSWORD, BaseTestCase, pdf, square
from acquisitions.models import Document
from parcels.models import LandParcel


def parcel_post(**over):
    data = {"survey_number": "N/77", "district": None, "village": "Testville", "owner_name": "Zed",
            "area_acres": "4.2", "land_type": "COMMERCIAL", "geometry": json.dumps(square(73.95))}
    data.update(over)
    return data


class LoginLogoutTests(BaseTestCase):
    def test_protected_pages_redirect_to_login(self):
        for name in ("portal:dashboard", "portal:parcel_list", "portal:parcel_create", "portal:case_list"):
            res = self.client.get(reverse(name))
            self.assertEqual(res.status_code, 302)
            self.assertTrue(res["Location"].startswith("/portal/login/?next="), name)

    def test_login_get_and_post(self):
        self.assertContains(self.client.get("/portal/login/"), "csrfmiddlewaretoken")
        res = self.client.post("/portal/login/", {"username": "officer_n", "password": PASSWORD})
        self.assertRedirects(res, "/portal/", fetch_redirect_response=False)
        self.assertIn("_auth_user_id", self.client.session)
        self.assertEqual(self.client.get("/portal/").status_code, 200)

    def test_login_wrong_password_shows_error(self):
        res = self.client.post("/portal/login/", {"username": "officer_n", "password": "bad"})
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Please enter a correct")

    def test_logout_clears_session(self):
        self.client.force_login(self.officer)
        self.assertEqual(self.client.get("/portal/logout/").status_code, 302)  # GET does not log out
        self.assertIn("_auth_user_id", self.client.session)
        res = self.client.post("/portal/logout/")
        self.assertRedirects(res, "/portal/login/", fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(self.client.get("/portal/").status_code, 302)

    def test_register_creates_citizen_and_logs_in(self):
        res = self.client.post("/portal/register/", {
            "username": "fresh", "first_name": "Fresh", "last_name": "User", "email": "f@example.test",
            "password1": "Pa55word-xyz-9", "password2": "Pa55word-xyz-9"})
        self.assertRedirects(res, "/portal/", fetch_redirect_response=False)
        from accounts.roles import get_role
        from django.contrib.auth import get_user_model

        self.assertEqual(get_role(get_user_model().objects.get(username="fresh")), "Citizen")


class CsrfTests(BaseTestCase):
    def test_post_without_csrf_token_is_forbidden(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.citizen)
        res = strict.post("/portal/parcels/new/", parcel_post(district=self.north.pk))
        self.assertEqual(res.status_code, 403)
        self.assertFalse(LandParcel.objects.filter(survey_number="N/77").exists())

    def test_forms_render_csrf_token_and_post_with_it_succeeds(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.citizen)
        page = strict.get("/portal/parcels/new/")
        self.assertContains(page, "csrfmiddlewaretoken")
        token = strict.cookies["csrftoken"].value
        res = strict.post("/portal/parcels/new/", {**parcel_post(district=self.north.pk), "csrfmiddlewaretoken": token})
        self.assertEqual(res.status_code, 302)


class ParcelViewTests(BaseTestCase):
    def test_list_get_filters_and_scoping(self):
        self.client.force_login(self.officer)
        res = self.client.get("/portal/parcels/", {"search": "N/2"})
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, self.parcel2.parcel_code)
        self.assertNotContains(res, self.parcel.parcel_code)
        self.assertNotContains(self.client.get("/portal/parcels/"), self.south_parcel.parcel_code)

    def test_empty_state(self):
        self.client.force_login(self.citizen)
        self.assertContains(self.client.get("/portal/parcels/", {"search": "zzzz"}), "No parcels match")

    def test_create_get_shows_form(self):
        self.client.force_login(self.citizen)
        res = self.client.get("/portal/parcels/new/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("form", res.context)

    def test_create_post_redirects_get_and_flashes_message(self):
        self.client.force_login(self.citizen)
        res = self.client.post("/portal/parcels/new/", parcel_post(district=self.north.pk))
        parcel = LandParcel.objects.get(survey_number="N/77")
        self.assertRedirects(res, f"/portal/parcels/{parcel.pk}/")
        self.assertEqual((parcel.owner_user, parcel.created_by), (self.citizen, self.citizen))
        self.assertEqual(parcel.verification_status, "UNVERIFIED")

    def test_create_post_invalid_rerenders_with_errors(self):
        self.client.force_login(self.citizen)
        res = self.client.post("/portal/parcels/new/", parcel_post(district=self.north.pk, area_acres="-1", geometry="oops"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "positive")
        self.assertContains(res, "not valid JSON")
        self.assertEqual(LandParcel.objects.filter(survey_number="N/77").count(), 0)

    def test_duplicate_survey_number_form_error(self):
        self.client.force_login(self.citizen)
        res = self.client.post("/portal/parcels/new/", parcel_post(district=self.north.pk, survey_number="N/1"))
        self.assertContains(res, "already exists")

    def test_detail_hidden_from_other_citizen_and_edit_rules(self):
        self.client.force_login(self.other_citizen)
        self.assertEqual(self.client.get(f"/portal/parcels/{self.parcel.pk}/").status_code, 404)
        self.client.force_login(self.citizen)
        res = self.client.post(f"/portal/parcels/{self.parcel.pk}/edit/", parcel_post(district=self.north.pk, survey_number="N/1", village="Renamed"))
        self.assertRedirects(res, f"/portal/parcels/{self.parcel.pk}/")
        self.parcel.refresh_from_db()
        self.assertEqual(self.parcel.village, "Renamed")
        self.parcel.verification_status = "VERIFIED"
        self.parcel.save()
        self.assertEqual(self.client.get(f"/portal/parcels/{self.parcel.pk}/edit/").status_code, 403)

    def test_delete_requires_post(self):
        self.client.force_login(self.admin)
        url = f"/portal/parcels/{self.south_parcel.pk}/delete/"
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertRedirects(self.client.post(url), "/portal/parcels/", fetch_redirect_response=False)


class CaseViewTests(BaseTestCase):
    url = property(lambda self: f"/portal/cases/{self.case.pk}/")

    def test_case_list_and_detail_scoping(self):
        self.client.force_login(self.citizen)
        self.assertContains(self.client.get("/portal/cases/"), f"#{self.case.pk}")
        self.client.force_login(self.other_citizen)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.client.force_login(self.officer_south)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_officer_review_post_redirects_and_records_history(self):
        self.client.force_login(self.officer)
        res = self.client.post(self.url, {"action": "review", "status": "UNDER_REVIEW", "remarks": "Reviewing"})
        self.assertRedirects(res, self.url)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, "UNDER_REVIEW")
        self.assertEqual(self.case.assigned_officer, self.officer)
        self.assertEqual(self.case.history.count(), 2)
        page = self.client.get(self.url)
        self.assertContains(page, "Reviewing")

    def test_review_validation_error(self):
        self.client.force_login(self.officer)
        res = self.client.post(self.url, {"action": "review", "status": "REJECTED", "remarks": ""})
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Remarks are required")
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, "SUBMITTED")

    def test_citizen_cannot_review(self):
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.post(self.url, {"action": "review", "status": "APPROVED"}).status_code, 403)
        self.assertNotContains(self.client.get(self.url), "Officer review")

    def test_upload_and_verify_flow(self):
        self.client.force_login(self.citizen)
        res = self.client.post(self.url, {"action": "upload", "document_type": "IDENTITY_PROOF", "file": pdf("id.pdf")})
        self.assertRedirects(res, self.url)
        doc = Document.objects.get()
        bad = self.client.post(self.url, {"action": "upload", "document_type": "OTHER", "file": pdf("virus.exe")})
        self.assertContains(bad, "Unsupported file type")
        self.assertEqual(Document.objects.count(), 1)
        self.client.force_login(self.officer)
        verify = f"/portal/documents/{doc.pk}/verify/"
        self.assertRedirects(self.client.post(verify, {"verification_status": "VERIFIED", "review_remarks": "ok"}), self.url)
        doc.refresh_from_db()
        self.assertEqual(doc.verification_status, "VERIFIED")
        self.assertEqual(self.client.get(f"/portal/documents/{doc.pk}/download/").status_code, 200)
        self.client.force_login(self.other_citizen)
        self.assertEqual(self.client.get(f"/portal/documents/{doc.pk}/download/").status_code, 404)

    def test_timeline_shown_to_citizen(self):
        self.case.change_status("UNDER_REVIEW", self.officer, "Reviewing it")
        self.client.force_login(self.citizen)
        page = self.client.get(self.url)
        self.assertContains(page, "Status timeline")
        self.assertContains(page, "Reviewing it")


class CookieSessionAndReportTests(BaseTestCase):
    def test_regex_route_resolves_with_named_group(self):
        match = resolve("/portal/reports/district/NORTH/")
        self.assertEqual(match.kwargs, {"district_code": "NORTH"})
        self.assertEqual(reverse("portal:district_report", kwargs={"district_code": "SOUTH"}), "/portal/reports/district/SOUTH/")
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get("/portal/reports/district/north/").status_code, 404)  # lowercase fails the regex

    def test_report_permissions_and_csv(self):
        self.client.force_login(self.officer)
        self.assertEqual(self.client.get("/portal/reports/district/NORTH/").status_code, 200)
        self.assertEqual(self.client.get("/portal/reports/district/SOUTH/").status_code, 403)
        csv = self.client.get("/portal/reports/district/NORTH/?export=csv")
        self.assertEqual(csv["Content-Type"], "text/csv")
        self.assertEqual(self.client.get("/portal/reports/district/NOPE/").status_code, 404)
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get("/portal/reports/district/NORTH/").status_code, 403)

    def test_district_filter_sets_cookie_and_session(self):
        self.client.force_login(self.admin)
        res = self.client.get("/portal/", {"district": "south"})
        self.assertEqual(res.cookies["last_district"].value, "SOUTH")
        self.assertEqual(res.cookies["last_district"]["samesite"], "Lax")
        self.assertEqual(self.client.session["last_district_filter"], "SOUTH")
        self.assertEqual(res.context["summary"]["total_parcels"], 1)

    def test_session_value_reused_without_param(self):
        self.client.force_login(self.admin)
        self.client.get("/portal/", {"district": "SOUTH"})
        res = self.client.get("/portal/")
        self.assertEqual(res.context["selected_district"], "SOUTH")
        self.assertEqual(res.context["summary"]["total_parcels"], 1)

    def test_cookie_fallback_for_new_session_and_clearing(self):
        self.client.force_login(self.admin)
        self.client.cookies["last_district"] = "NORTH"
        res = self.client.get("/portal/")
        self.assertEqual(res.context["selected_district"], "NORTH")
        cleared = self.client.get("/portal/", {"district": ""})
        self.assertEqual(cleared.cookies["last_district"]["max-age"], 0)
        self.assertEqual(cleared.context["selected_district"], "")

    def test_dashboard_counts_session_visits(self):
        self.client.force_login(self.admin)
        self.client.get("/portal/")
        self.assertEqual(self.client.get("/portal/").context["visits"], 2)

    def test_dashboard_aggregation_in_template(self):
        self.client.force_login(self.admin)
        res = self.client.get("/portal/")
        self.assertEqual(res.context["summary"]["total_parcels"], 3)
        self.assertContains(res, "Total parcels")
        self.assertTemplateUsed(res, "base.html")
        self.assertTemplateUsed(res, "portal/dashboard.html")


class ErrorPageTests(BaseTestCase):
    def test_custom_404_and_403_templates(self):
        self.client.force_login(self.citizen)
        res = self.client.get("/portal/parcels/999999/")
        self.assertEqual(res.status_code, 404)
        self.assertTemplateUsed(res, "404.html")
        self.assertTemplateUsed(self.client.get("/portal/reports/district/NORTH/"), "403.html")

    def test_output_is_escaped(self):
        self.parcel.village = "<script>alert(1)</script>"
        self.parcel.save()
        self.client.force_login(self.citizen)
        res = self.client.get(f"/portal/parcels/{self.parcel.pk}/")
        self.assertNotContains(res, "<script>alert(1)</script>")
        self.assertContains(res, "&lt;script&gt;")
