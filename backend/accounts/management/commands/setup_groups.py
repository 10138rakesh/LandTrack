"""Create the three role groups and assign model permissions consistently."""
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from accounts.roles import ADMIN, CITIZEN, OFFICER

# (app_label, model) -> actions per role
MODELS = [
    ("districts", "district"),
    ("accounts", "userprofile"),
    ("parcels", "landparcel"),
    ("projects", "acquisitionproject"),
    ("acquisitions", "acquisitioncase"),
    ("acquisitions", "document"),
    ("acquisitions", "statushistory"),
]

ALL = {"add", "change", "delete", "view"}
MATRIX = {
    ADMIN: {m: ALL for m in MODELS},
    OFFICER: {
        ("districts", "district"): {"view"},
        ("accounts", "userprofile"): {"view"},
        ("parcels", "landparcel"): {"add", "change", "view"},
        ("projects", "acquisitionproject"): {"add", "change", "view"},
        ("acquisitions", "acquisitioncase"): {"add", "change", "view"},
        ("acquisitions", "document"): {"change", "view"},
        ("acquisitions", "statushistory"): {"add", "view"},
    },
    CITIZEN: {
        ("districts", "district"): {"view"},
        ("parcels", "landparcel"): {"add", "change", "view"},
        ("projects", "acquisitionproject"): {"view"},
        ("acquisitions", "acquisitioncase"): {"view"},
        ("acquisitions", "document"): {"add", "view"},
        ("acquisitions", "statushistory"): {"view"},
    },
}


def setup_groups():
    for role, models in MATRIX.items():
        group, _ = Group.objects.get_or_create(name=role)
        perms = []
        for (app, model), actions in models.items():
            codenames = [f"{a}_{model}" for a in actions]
            perms += list(Permission.objects.filter(content_type__app_label=app, codename__in=codenames))
        group.permissions.set(perms)
    return list(MATRIX)


class Command(BaseCommand):
    help = "Create the Administrator, District Officer and Citizen groups with their model permissions."

    def handle(self, *args, **options):
        for role in setup_groups():
            if options["verbosity"] > 0:
                self.stdout.write(self.style.SUCCESS(f"Group ready: {role}"))
