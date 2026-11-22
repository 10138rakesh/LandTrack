import json

from django import forms
from django.core.exceptions import ValidationError

from accounts.roles import ADMIN, CITIZEN, OFFICER, get_district, get_role
from districts.models import District

from .models import LandParcel
from .validators import validate_polygon

SAMPLE_GEOJSON = (
    '{"type": "Polygon", "coordinates": [[[73.80, 18.50], [73.81, 18.50], [73.81, 18.51], [73.80, 18.51], [73.80, 18.50]]]}'
)


class ParcelForm(forms.ModelForm):
    geometry = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 6, "spellcheck": "false", "placeholder": SAMPLE_GEOJSON}),
        help_text="GeoJSON Polygon, coordinates as [longitude, latitude]. Rings must be closed.",
    )

    class Meta:
        model = LandParcel
        fields = [
            "survey_number", "district", "village", "owner_name", "owner_contact",
            "area_acres", "land_type", "geometry", "verification_status",
        ]

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        role = get_role(user)
        if role == OFFICER:
            district = get_district(user)
            self.fields["district"].queryset = District.objects.filter(pk=district.pk if district else None)
        if role not in (ADMIN, OFFICER):
            del self.fields["verification_status"]
            if not self.instance.pk and user is not None:
                self.fields["owner_name"].initial = user.get_full_name() or user.get_username()
        if self.instance.pk and self.instance.geometry:
            self.initial["geometry"] = json.dumps(self.instance.geometry)

    def clean_area_acres(self):
        area = self.cleaned_data["area_acres"]
        if area is None or area <= 0:
            raise ValidationError("Area must be a positive number of acres.")
        return area

    def clean_geometry(self):
        raw = self.cleaned_data["geometry"]
        try:
            data = json.loads(raw)
        except (TypeError, ValueError):
            raise ValidationError("Geometry is not valid JSON.")
        validate_polygon(data)  # raises ValidationError with a specific message
        return data

    def save(self, commit=True):
        parcel = super().save(commit=False)
        if not parcel.pk:
            parcel.created_by = self.user
            if get_role(self.user) == CITIZEN:
                parcel.owner_user = self.user
        if commit:
            parcel.save()
        return parcel
