from django.contrib import admin

from .models import PassportOffice, RenewalApplication


@admin.register(PassportOffice)
class PassportOfficeAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "is_active")
    list_filter = ("is_active", "city")
    search_fields = ("name", "city")


@admin.register(RenewalApplication)
class RenewalApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "reference", "surname", "first_names", "old_passport_number",
        "service_type", "status", "collection_office", "created_at",
    )
    list_filter = ("status", "service_type", "collection_office", "created_at")
    search_fields = ("reference", "surname", "first_names", "national_id_number", "old_passport_number", "email")
    readonly_fields = ("reference", "created_at", "updated_at")
    list_editable = ("status",)
    date_hierarchy = "created_at"
    actions = ["mark_under_review", "mark_ready"]
    fieldsets = (
        ("Application", {"fields": ("reference", "status", "staff_notes", "biometrics_appointment")}),
        ("Applicant", {"fields": (
            "first_names", "surname", "date_of_birth", "gender", "place_of_birth", "national_id_number",
        )}),
        ("Expired passport", {"fields": (
            "old_passport_number", "old_passport_issue_date", "old_passport_expiry_date",
        )}),
        ("Contact", {"fields": ("email", "phone", "residential_address")}),
        ("Service", {"fields": ("service_type", "collection_office")}),
        ("Documents", {"fields": ("photo", "old_passport_scan", "national_id_scan", "declaration_accepted")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )

    @admin.action(description="Mark selected as Under review")
    def mark_under_review(self, request, queryset):
        queryset.update(status=RenewalApplication.Status.UNDER_REVIEW)

    @admin.action(description="Mark selected as Ready for collection")
    def mark_ready(self, request, queryset):
        queryset.update(status=RenewalApplication.Status.READY)
