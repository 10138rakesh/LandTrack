from accounts.testutils import BaseTestCase
from acquisitions.models import AcquisitionCase
from projects.models import AcquisitionProject
from reports.services import dashboard_summary


class DashboardTests(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # a second project in the south district with an approved case
        cls.south_project = AcquisitionProject.objects.create(
            project_code="PRJ-S", name="South", purpose="x", district=cls.south,
            status="ACTIVE", created_by=cls.officer_south)
        cls.south_case = AcquisitionCase.open_for(cls.south_project, cls.south_parcel, cls.officer_south)
        cls.south_case.change_status("APPROVED", cls.officer_south)
        cls.case2 = AcquisitionCase.open_for(cls.project, cls.parcel2, cls.officer)
        cls.case2.change_status("REJECTED", cls.officer, "no")

    def summary(self, user, **params):
        return dashboard_summary(user, params)

    def test_admin_totals(self):
        s = self.summary(self.admin)
        self.assertEqual(s["total_parcels"], 3)
        self.assertEqual(s["active_projects"], 2)
        self.assertEqual(s["pending_cases"], 1)       # north case still SUBMITTED
        self.assertEqual(s["approved_cases"], 1)
        self.assertEqual(s["total_cases"], 3)
        self.assertEqual(s["total_area_under_acquisition"], 10.0)  # rejected parcel excluded: 5 + 5
        counts = {r["status"]: r["count"] for r in s["status_distribution"]}
        self.assertEqual((counts["SUBMITTED"], counts["APPROVED"], counts["REJECTED"], counts["COMPLETED"]), (1, 1, 1, 0))

    def test_district_filter_and_scoping(self):
        s = self.summary(self.admin, district="SOUTH")
        self.assertEqual((s["total_parcels"], s["total_cases"], s["approved_cases"]), (1, 1, 1))
        self.assertEqual([r["code"] for r in s["district_summary"]], ["SOUTH"])
        officer = self.summary(self.officer)  # scoped to NORTH without any filter
        self.assertEqual((officer["total_parcels"], officer["total_cases"], officer["approved_cases"]), (2, 2, 0))
        # an officer filtering to a foreign district still sees nothing from it
        self.assertEqual(self.summary(self.officer, district="SOUTH")["total_cases"], 0)

    def test_citizen_sees_only_own(self):
        s = self.summary(self.citizen)
        self.assertEqual((s["total_parcels"], s["total_cases"]), (1, 1))

    def test_project_and_status_filters(self):
        s = self.summary(self.admin, project="PRJ-1", status="REJECTED")
        self.assertEqual(s["total_cases"], 1)
        self.assertEqual(s["project_summary"][0]["status_counts"]["REJECTED"], 1)

    def test_updates_after_workflow_action(self):
        before = self.summary(self.admin)["approved_cases"]
        self.api(self.officer).patch(f"/api/cases/{self.case.pk}/", {"status": "APPROVED"})
        self.assertEqual(self.summary(self.admin)["approved_cases"], before + 1)
        self.assertEqual(self.summary(self.admin)["pending_cases"], 0)

    def test_summary_endpoints(self):
        res = self.api(self.admin).get("/api/dashboard/summary/?district=NORTH")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["total_parcels"], 2)
        self.assertEqual(self.api(self.admin).get("/api/reports/district-summary/").status_code, 200)
        self.assertEqual(self.api(self.admin).get("/api/reports/project-summary/").data["results"][0]["project_code"], "PRJ-1")
        self.assertEqual(self.api().get("/api/dashboard/summary/").status_code, 401)

    def test_csv_export(self):
        res = self.api(self.officer).get("/api/reports/cases.csv?status=SUBMITTED")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Content-Type"], "text/csv")
        lines = res.content.decode().strip().splitlines()
        self.assertEqual(len(lines), 2)  # header + the one submitted case in the officer's district
        self.assertIn("PRJ-1", lines[1])
        self.assertEqual(self.api(self.citizen).get("/api/reports/cases.csv").status_code, 403)

    def test_csv_neutralises_formulas(self):
        self.project.name = "=HYPERLINK(\"x\")"
        self.project.save()
        body = self.api(self.admin).get("/api/reports/cases.csv").content.decode()
        self.assertIn("'=HYPERLINK", body)
