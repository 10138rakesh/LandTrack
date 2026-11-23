from django.contrib import admin

from .models import AcquisitionProject


@admin.register(AcquisitionProject)
class AcquisitionProjectAdmin(admin.ModelAdmin):
    list_display = ["project_code", "name", "district", "status", "target_date", "created_by", "created_at"]
    list_filter = ["status", "district"]
    search_fields = ["project_code", "name", "purpose"]
    readonly_fields = ["created_at", "updated_at"]
    list_select_related = ["district", "created_by"]
