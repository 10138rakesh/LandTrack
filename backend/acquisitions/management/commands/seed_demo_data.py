"""Repeatable synthetic demo dataset. Everything created here is fictional."""
import math

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.roles import ADMIN, CITIZEN, OFFICER
from acquisitions.models import AcquisitionCase, Document, StatusHistory
from districts.models import District
from parcels.models import LandParcel
from projects.models import AcquisitionProject

User = get_user_model()
PASSWORD = "Demo@12345"
S = AcquisitionCase.Status

# Fictional region drawn on a real basemap so polygons are easy to see (synthetic boundaries only).
DISTRICTS = [
    ("NV", "North Valley", 18.560, 73.760),
    ("RS", "Riverside", 18.560, 73.840),
    ("HL", "Highland", 18.490, 73.760),
    ("CS", "Coastal", 18.490, 73.840),
]
VILLAGES = {"NV": ["Aldermoor", "Fenwick"], "RS": ["Brookvale", "Willowford"],
            "HL": ["Stonecrest", "Pinehurst"], "CS": ["Saltmarsh", "Harbourlight"]}
LAND_TYPES = ["AGRICULTURAL", "RESIDENTIAL", "COMMERCIAL", "OTHER"]
CITIZENS = [("citizen1", "Asha", "Verma"), ("citizen2", "Rohan", "Iyer"), ("citizen3", "Meera", "Nair")]

# case plan: (district code, parcel index, project code, final status path)
PATH = {
    S.SUBMITTED: [],
    S.UNDER_REVIEW: [S.UNDER_REVIEW],
    S.DOCUMENTS_REQUIRED: [S.UNDER_REVIEW, S.DOCUMENTS_REQUIRED],
    S.VERIFIED: [S.UNDER_REVIEW, S.VERIFIED],
    S.APPROVED: [S.UNDER_REVIEW, S.VERIFIED, S.APPROVED],
    S.REJECTED: [S.UNDER_REVIEW, S.REJECTED],
    S.COMPLETED: [S.UNDER_REVIEW, S.VERIFIED, S.APPROVED, S.COMPLETED],
}
CASE_PLAN = [
    ("NV", 0, "NV-ROAD-01", S.SUBMITTED), ("NV", 1, "NV-ROAD-01", S.UNDER_REVIEW),
    ("NV", 2, "NV-ROAD-01", S.DOCUMENTS_REQUIRED), ("NV", 3, "NV-ROAD-01", S.VERIFIED),
    ("NV", 4, "NV-ROAD-01", S.APPROVED), ("NV", 5, "NV-ROAD-01", S.REJECTED),
    ("RS", 0, "RS-CLINIC-01", S.SUBMITTED), ("RS", 1, "RS-CLINIC-01", S.UNDER_REVIEW),
    ("RS", 2, "RS-CLINIC-01", S.APPROVED),
    ("HL", 0, "HL-CANAL-01", S.COMPLETED), ("HL", 1, "HL-CANAL-01", S.COMPLETED),
    ("HL", 2, "HL-CANAL-01", S.APPROVED),
]
PROJECTS = [
    ("NV-ROAD-01", "NV", "Valley Link Road (synthetic)", "Road", AcquisitionProject.Status.ACTIVE),
    ("RS-CLINIC-01", "RS", "Riverside Community Clinic (synthetic)", "Public facility", AcquisitionProject.Status.ACTIVE),
    ("HL-CANAL-01", "HL", "Highland Canal Extension (synthetic)", "Irrigation infrastructure", AcquisitionProject.Status.COMPLETED),
    ("CS-PORT-01", "CS", "Coastal Port Access Road (synthetic)", "Infrastructure", AcquisitionProject.Status.DRAFT),
]


def polygon(lon, lat, w, h, skew):
    """A slightly irregular quadrilateral (GeoJSON, [lon, lat], closed ring)."""
    ring = [[lon, lat], [lon + w, lat + skew], [lon + w - skew, lat + h], [lon + skew, lat + h + skew], [lon, lat]]
    return {"type": "Polygon", "coordinates": [[[round(x, 6), round(y, 6)] for x, y in ring]]}


def area_acres(geometry):
    """Planar shoelace area on an equirectangular projection -> acres."""
    ring = geometry["coordinates"][0]
    lat0 = math.radians(sum(p[1] for p in ring) / len(ring))
    pts = [(p[0] * 111320 * math.cos(lat0), p[1] * 110540) for p in ring]
    area = abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:]))) / 2
    return round(area / 4046.8564224, 4)


class Command(BaseCommand):
    help = "Create a repeatable synthetic demonstration dataset (safe to run multiple times)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing demo records first.")

    @transaction.atomic
    def handle(self, *args, **opts):
        call_command("setup_groups", verbosity=0)
        if opts["reset"]:
            self.reset()
        districts = {c: District.objects.get_or_create(code=c, defaults={"name": n})[0] for c, n, *_ in DISTRICTS}
        admin = self.user("admin", "System", "Admin", ADMIN, None, superuser=True)
        officers = {c: self.user(f"officer_{c.lower()}", "Officer", d.name.split()[0], OFFICER, d)
                    for c, d in districts.items()}
        citizens = [self.user(u, f, l, CITIZEN, districts["NV"]) for u, f, l in CITIZENS]
        parcels = self.parcels(districts, admin, citizens)
        projects = {}
        for code, dcode, name, purpose, status in PROJECTS:
            projects[code], _ = AcquisitionProject.objects.get_or_create(
                project_code=code,
                defaults={"name": name, "district": districts[dcode], "purpose": purpose, "status": status,
                          "description": "Synthetic demonstration project.", "created_by": officers[dcode]})
        n_cases = 0
        for dcode, idx, pcode, final in CASE_PLAN:
            parcel, project, officer = parcels[dcode][idx], projects[pcode], officers[dcode]
            if AcquisitionCase.objects.filter(project=project, parcel=parcel).exists():
                continue
            case = AcquisitionCase.open_for(project, parcel, officer)
            case.assigned_officer = officer
            case.proposed_compensation = round(float(parcel.area_acres) * 85000, 2)
            case.save(update_fields=["assigned_officer", "proposed_compensation", "updated_at"])
            for step in PATH[final]:
                remark = {S.DOCUMENTS_REQUIRED: "Please upload a current ownership record.",
                          S.REJECTED: "Boundary conflicts with a protected area (synthetic).",
                          S.APPROVED: "Approved after verification.", S.COMPLETED: "Acquisition completed."}.get(step, "")
                case.change_status(step, officer, remark)
            self.documents(case, parcel, officer)
            n_cases += 1
        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready: {len(districts)} districts, {LandParcel.objects.count()} parcels, "
            f"{AcquisitionProject.objects.count()} projects, {AcquisitionCase.objects.count()} cases "
            f"({n_cases} new). All records are synthetic."))
        self.stdout.write(f"Demo password for every account: {PASSWORD}")

    def reset(self):
        StatusHistory.objects.all().delete()
        Document.objects.all().delete()
        AcquisitionCase.objects.all().delete()
        AcquisitionProject.objects.all().delete()
        LandParcel.objects.all().delete()

    def user(self, username, first, last, role, district, superuser=False):
        user, created = User.objects.get_or_create(username=username, defaults={
            "first_name": first, "last_name": last, "email": f"{username}@landtrack.example"})
        if created or not user.check_password(PASSWORD):
            user.set_password(PASSWORD)
        user.is_staff = superuser or role == ADMIN
        user.is_superuser = superuser
        user.save()
        user.groups.set([Group.objects.get(name=role)])
        user.profile.district = district
        user.profile.save()
        return user

    def parcels(self, districts, admin, citizens):
        out = {}
        for code, _name, lat0, lon0 in DISTRICTS:
            out[code] = []
            for i in range(6):
                row, col = divmod(i, 3)
                w, h = 0.003 + 0.0008 * ((i * 7) % 5), 0.003 + 0.0006 * ((i * 3) % 5)
                geometry = polygon(lon0 + col * 0.012, lat0 + row * 0.011, w, h, 0.0004 * (i % 3))
                owner = citizens[i % len(citizens)] if code == "NV" else None
                parcel, _ = LandParcel.objects.get_or_create(
                    district=districts[code], survey_number=f"{code}/{100 + i}",
                    defaults={
                        "village": VILLAGES[code][i % 2],
                        "owner_user": owner,
                        "owner_name": owner.get_full_name() if owner else f"Synthetic Owner {code}-{i + 1}",
                        "owner_contact": "synthetic@example.test",
                        "area_acres": area_acres(geometry), "land_type": LAND_TYPES[(i + len(code)) % 4],
                        "geometry": geometry,
                        "verification_status": ["VERIFIED", "VERIFIED", "UNVERIFIED", "VERIFIED", "DISPUTED", "VERIFIED"][i],
                        "created_by": admin,
                    })
                out[code].append(parcel)
        return out

    def documents(self, case, parcel, officer):
        uploader = parcel.owner_user or officer
        verified = case.status in (S.VERIFIED, S.APPROVED, S.COMPLETED)
        doc = Document(case=case, document_type=Document.DocumentType.OWNERSHIP, uploaded_by=uploader,
                       verification_status="VERIFIED" if verified else "PENDING",
                       review_remarks="Checked against registry (synthetic)." if verified else "")
        doc.file.save("ownership_record.pdf", ContentFile(b"%PDF-1.4\n% Synthetic demo document\n"), save=False)
        doc.save()
