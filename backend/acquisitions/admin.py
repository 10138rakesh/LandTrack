from django.contrib import admin

from .models import AcquisitionCase, Document, StatusHistory


class DocumentInline(admin.TabularInline):
    model = Document
    extra = 0
    readonly_fields = ["created_at", "original_name"]


class StatusHistoryInline(admin.TabularInline):
    model = StatusHistory
    extra = 0
    readonly_fields = ["created_at"]


@admin.register(AcquisitionCase)
class AcquisitionCaseAdmin(admin.ModelAdmin):
    list_display = ["id", "project", "parcel", "status", "assigned_officer", "created_at"]
    list_filter = ["status", "project__district", "project"]
    search_fields = ["parcel__parcel_code", "parcel__survey_number", "parcel__owner_name", "project__project_code"]
    readonly_fields = ["created_at", "updated_at"]
    list_select_related = ["project", "parcel", "assigned_officer"]
    inlines = [DocumentInline, StatusHistoryInline]


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ["id", "case", "document_type", "verification_status", "uploaded_by", "created_at"]
    list_filter = ["document_type", "verification_status"]
    search_fields = ["case__parcel__parcel_code", "original_name", "uploaded_by__username"]
    readonly_fields = ["created_at", "original_name"]


@admin.register(StatusHistory)
class StatusHistoryAdmin(admin.ModelAdmin):
    list_display = ["case", "previous_status", "new_status", "changed_by", "created_at"]
    list_filter = ["new_status"]
    search_fields = ["case__parcel__parcel_code", "remarks"]
    readonly_fields = ["created_at"]
