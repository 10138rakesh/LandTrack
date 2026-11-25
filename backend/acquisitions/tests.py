import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile

from accounts.testutils import BaseTestCase, pdf
from acquisitions.models import Document


class CaseApiTests(BaseTestCase):
    url = property(lambda self: f"/api/cases/{self.case.pk}/")

    def test_listing_is_scoped(self):
        self.assertEqual(self.api(self.admin).get("/api/cases/").data["count"], 1)
        self.assertEqual(self.api(self.officer).get("/api/cases/").data["count"], 1)
        self.assertEqual(self.api(self.officer_south).get("/api/cases/").data["count"], 0)
        self.assertEqual(self.api(self.citizen).get("/api/cases/").data["count"], 1)
        self.assertEqual(self.api(self.other_citizen).get("/api/cases/").data["count"], 0)
        self.assertEqual(self.api(self.other_citizen).get(self.url).status_code, 404)

    def test_filters(self):
        api = self.api(self.admin)
        self.assertEqual(api.get("/api/cases/?status=SUBMITTED").data["count"], 1)
        self.assertEqual(api.get("/api/cases/?status=APPROVED").data["count"], 0)
        self.assertEqual(api.get(f"/api/cases/?project={self.project.pk}&district=NORTH").data["count"], 1)
        self.assertEqual(api.get("/api/cases/?search=N/1").data["count"], 1)
        self.assertEqual(api.get("/api/cases/?date_from=2999-01-01").data["count"], 0)

    def test_status_update_writes_history(self):
        res = self.api(self.officer).patch(self.url, {"status": "UNDER_REVIEW", "remarks": "Started"})
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["status"], "UNDER_REVIEW")
        history = self.api(self.citizen).get(self.url + "history/").data
        self.assertEqual([h["new_status"] for h in history], ["SUBMITTED", "UNDER_REVIEW"])
        self.assertEqual(history[1]["previous_status"], "SUBMITTED")
        self.assertEqual(history[1]["remarks"], "Started")

    def test_remarks_required_for_reject_and_documents_required(self):
        api = self.api(self.officer)
        for status in ("REJECTED", "DOCUMENTS_REQUIRED"):
            res = api.patch(self.url, {"status": status})
            self.assertEqual(res.status_code, 400)
            self.assertIn("remarks", res.json()["error"]["details"])
        self.assertEqual(api.patch(self.url, {"status": "REJECTED", "remarks": "Out of scope"}).status_code, 200)

    def test_citizen_and_foreign_officer_cannot_update(self):
        self.assertEqual(self.api(self.citizen).patch(self.url, {"status": "APPROVED"}).status_code, 403)
        self.assertEqual(self.api(self.officer_south).patch(self.url, {"status": "APPROVED"}).status_code, 404)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, "SUBMITTED")

    def test_invalid_status_and_assignment(self):
        api = self.api(self.officer)
        self.assertEqual(api.patch(self.url, {"status": "NOPE"}).status_code, 400)
        self.assertEqual(api.patch(self.url, {"assigned_officer": self.officer_south.pk}).status_code, 400)
        res = api.patch(self.url, {"assigned_officer": self.officer.pk, "proposed_compensation": "125000.50"})
        self.assertEqual((res.status_code, res.data["assigned_officer"]), (200, self.officer.pk))


class DocumentApiTests(BaseTestCase):
    url = property(lambda self: f"/api/cases/{self.case.pk}/documents/")

    def upload(self, user, file=None, **extra):
        return self.api(user).post(self.url, {"document_type": "OWNERSHIP_RECORD", "file": file or pdf(), **extra}, format="multipart")

    def test_citizen_uploads_to_own_case(self):
        res = self.upload(self.citizen)
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.data["verification_status"], "PENDING")
        self.assertEqual(Document.objects.get().uploaded_by, self.citizen)
        self.assertNotIn("/media/", res.data["download_url"])

    def test_other_citizen_cannot_upload(self):
        self.assertEqual(self.upload(self.other_citizen).status_code, 404)

    def test_file_type_and_size_validated(self):
        res = self.upload(self.citizen, SimpleUploadedFile("evil.exe", b"MZ", content_type="application/octet-stream"))
        self.assertEqual(res.status_code, 400)
        self.assertIn("file", res.json()["error"]["details"])
        big = SimpleUploadedFile("big.pdf", b"0" * (5 * 1024 * 1024 + 1), content_type="application/pdf")
        self.assertEqual(self.upload(self.citizen, big).status_code, 400)
        self.assertEqual(Document.objects.count(), 0)

    def test_upload_after_documents_required_returns_case_to_review(self):
        self.case.change_status("DOCUMENTS_REQUIRED", self.officer, "Need deed")
        self.upload(self.citizen)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, "UNDER_REVIEW")
        self.assertEqual(self.case.history.count(), 3)

    def test_verify_document(self):
        doc_id = self.upload(self.citizen).data["id"]
        url = f"/api/documents/{doc_id}/verify/"
        self.assertEqual(self.api(self.citizen).patch(url, {"verification_status": "VERIFIED"}).status_code, 403)
        self.assertEqual(self.api(self.officer_south).patch(url, {"verification_status": "VERIFIED"}).status_code, 404)
        self.assertEqual(self.api(self.officer).patch(url, {"verification_status": "REJECTED"}).status_code, 400)  # remarks needed
        res = self.api(self.officer).patch(url, {"verification_status": "VERIFIED", "review_remarks": "OK"})
        self.assertEqual((res.status_code, res.data["verification_status"]), (200, "VERIFIED"))

    def test_download_is_authorised(self):
        doc_id = self.upload(self.citizen).data["id"]
        url = f"/api/documents/{doc_id}/download/"
        self.assertEqual(self.api().get(url).status_code, 401)
        self.assertEqual(self.api(self.other_citizen).get(url).status_code, 404)
        res = self.api(self.officer).get(url)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(b"%PDF" in b"".join(res.streaming_content))
