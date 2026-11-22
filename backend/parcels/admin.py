from django.contrib import admin

from .models import LandParcel


@admin.register(LandParcel)
class LandParcelAdmin(admin.ModelAdmin):
    list_display = ["parcel_code", "survey_number", "district", "village", "owner_name", "area_acres",
                    "land_type", "verification_status"]
    list_filter = ["district", "land_type", "verification_status"]
    search_fields = ["parcel_code", "survey_number", "owner_name", "village"]
    readonly_fields = ["parcel_code", "created_at", "updated_at"]
    list_select_related = ["district"]
