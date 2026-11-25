"""Shared fixtures for the test-suite."""
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.roles import ADMIN, CITIZEN, OFFICER
from acquisitions.models import AcquisitionCase
from districts.models import District
from parcels.models import LandParcel
from projects.models import AcquisitionProject

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!"
_MEDIA = tempfile.mkdtemp(prefix="landtrack-test-media-")


def square(lon=73.80, lat=18.50, size=0.004):
    return {"type": "Polygon", "coordinates": [[
        [lon, lat], [lon + size, lat], [lon + size, lat + size], [lon, lat + size], [lon, lat]]]}


def pdf(name="deed.pdf", size=64):
    return SimpleUploadedFile(name, b"%PDF-1.4 " + b"x" * size, content_type="application/pdf")


@override_settings(MEDIA_ROOT=_MEDIA)
class BaseTestCase(TestCase):
    """Creates two districts, one user per role (plus a second district officer) and sample records."""

    @classmethod
    def setUpTestData(cls):
        call_command("setup_groups", verbosity=0)
        cls.north = District.objects.create(name="North", code="NORTH")
        cls.south = District.objects.create(name="South", code="SOUTH")
        cls.admin = cls.make_user("admin1", ADMIN)
        cls.officer = cls.make_user("officer_n", OFFICER, cls.north)
        cls.officer_south = cls.make_user("officer_s", OFFICER, cls.south)
        cls.citizen = cls.make_user("citizen1", CITIZEN, cls.north)
        cls.other_citizen = cls.make_user("citizen2", CITIZEN, cls.north)
        cls.parcel = cls.make_parcel("N/1", cls.north, cls.citizen)
        cls.parcel2 = cls.make_parcel("N/2", cls.north, cls.other_citizen, lon=73.81)
        cls.south_parcel = cls.make_parcel("S/1", cls.south, None, lon=74.5)
        cls.project = AcquisitionProject.objects.create(
            project_code="PRJ-1", name="North Road", purpose="Road", district=cls.north,
            status=AcquisitionProject.Status.ACTIVE, created_by=cls.officer)
        cls.case = AcquisitionCase.open_for(cls.project, cls.parcel, cls.officer)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(_MEDIA, ignore_errors=True)

    @staticmethod
    def make_user(username, role, district=None):
        from django.contrib.auth.models import Group

        user = User.objects.create_user(username, f"{username}@example.test", PASSWORD, first_name=username.title())
        user.groups.add(Group.objects.get(name=role))
        user.profile.district = district
        user.profile.save()
        if role == ADMIN:
            user.is_staff = True
            user.save()
        return user

    @staticmethod
    def make_parcel(survey, district, owner, lon=73.80, area="5.0", **extra):
        return LandParcel.objects.create(
            survey_number=survey, district=district, village="Testville", owner_user=owner,
            owner_name=owner.get_username() if owner else "Nobody", area_acres=area, land_type="AGRICULTURAL",
            geometry=square(lon), created_by=owner or User.objects.filter(is_staff=True).first() or User.objects.first(),
            **extra)

    def api(self, user=None):
        client = APIClient()
        if user:
            client.force_authenticate(user)
        return client
