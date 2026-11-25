from accounts.testutils import BaseTestCase
from acquisitions.models import AcquisitionCase
from projects.models import AcquisitionProject


class ProjectApiTests(BaseTestCase):
    def new_project(self, user, **over):
        data = {"project_code": "PRJ-2", "name": "Clinic", "purpose": "Facility", "district": self.north.pk,
                "description": "d", "target_date": "2027-01-31"}
        data.update(over)
        return self.api(user).post("/api/projects/", data)

    def test_officer_and_admin_can_create_citizen_cannot(self):
        self.assertEqual(self.new_project(self.officer).status_code, 201)
        self.assertEqual(self.new_project(self.admin, project_code="PRJ-3").status_code, 201)
        self.assertEqual(self.new_project(self.citizen, project_code="PRJ-4").status_code, 403)

    def test_officer_other_district_and_duplicate_code_rejected(self):
        self.assertEqual(self.new_project(self.officer, district=self.south.pk).status_code, 400)
        self.assertEqual(self.new_project(self.officer, project_code="prj-1").status_code, 400)

    def test_list_scoping_and_aggregates(self):
        res = self.api(self.officer).get("/api/projects/")
        self.assertEqual(res.data["count"], 1)
        row = res.data["results"][0]
        self.assertEqual((row["parcel_count"], float(row["total_area"])), (1, 5.0))
        self.assertEqual(self.api(self.officer_south).get("/api/projects/").data["count"], 0)
        self.assertEqual(self.api(self.citizen).get("/api/projects/").data["count"], 1)  # has a case in it
        self.assertEqual(self.api(self.other_citizen).get("/api/projects/").data["count"], 0)

    def test_select_parcels_creates_cases_and_history(self):
        url = f"/api/projects/{self.project.pk}/select-parcels/"
        res = self.api(self.officer).post(url, {"parcel_ids": [self.parcel.pk, self.parcel2.pk]})
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.data["created_count"], 1)                      # parcel 1 already had a case
        self.assertEqual(res.data["skipped_parcel_ids"], [self.parcel.pk])  # duplicate prevented
        case = AcquisitionCase.objects.get(project=self.project, parcel=self.parcel2)
        self.assertEqual(case.status, "SUBMITTED")
        self.assertEqual(case.history.count(), 1)
        self.assertEqual(AcquisitionCase.objects.filter(project=self.project).count(), 2)

    def test_select_parcels_validation(self):
        url = f"/api/projects/{self.project.pk}/select-parcels/"
        api = self.api(self.admin)
        self.assertEqual(api.post(url, {"parcel_ids": [self.south_parcel.pk]}).status_code, 400)  # wrong district
        self.assertEqual(api.post(url, {"parcel_ids": [999999]}).status_code, 400)
        self.assertEqual(api.post(url, {"parcel_ids": []}).status_code, 400)
        self.assertEqual(self.api(self.citizen).post(url, {"parcel_ids": [self.parcel.pk]}).status_code, 403)
        self.assertEqual(self.api(self.officer_south).post(url, {"parcel_ids": [self.parcel.pk]}).status_code, 404)

    def test_completed_project_rejects_selection(self):
        self.project.status = "COMPLETED"
        self.project.save()
        res = self.api(self.officer).post(f"/api/projects/{self.project.pk}/select-parcels/", {"parcel_ids": [self.parcel2.pk]})
        self.assertEqual(res.status_code, 400)

    def test_complete_via_patch_and_delete_protection(self):
        api = self.api(self.officer)
        self.assertEqual(api.patch(f"/api/projects/{self.project.pk}/", {"status": "COMPLETED"}).data["status"], "COMPLETED")
        self.assertEqual(api.delete(f"/api/projects/{self.project.pk}/").status_code, 400)
        empty = AcquisitionProject.objects.create(project_code="E", name="E", purpose="p", district=self.north, created_by=self.officer)
        self.assertEqual(api.delete(f"/api/projects/{empty.pk}/").status_code, 204)

    def test_project_cases_endpoint(self):
        res = self.api(self.officer).get(f"/api/projects/{self.project.pk}/cases/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 1)
