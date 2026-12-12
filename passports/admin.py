from django.contrib import admin

from .models import ApplicationEvent, PassportOffice, RenewalApplication


@admin.register(PassportOffice)
class PassportOfficeAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "is_active")
    list_filter = ("is_active", "city")
    search_fields = ("name", "city")


class ApplicationEventInline(admin.TabularInline):
    model = ApplicationEvent
    extra = 0
    can_delete = False
    readonly_fields = ("created_at", "actor", "from_status", "to_status", "message")

    def has_add_permission(self, request, obj=None):
        return False


def _log_status_change(application, user, old_status):
    if old_status != application.status:
        ApplicationEvent.objects.create(
            application=application, actor=user, from_status=old_status or "",
            to_status=application.status, message=f"Status changed to {application.get_status_display()}",
        )


@admin.register(RenewalApplication)
class RenewalApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "reference", "surname", "first_names", "old_passport_number",
        "service_type", "status", "collection_office", "created_at",
    )
    list_filter = ("status", "service_type", "collection_office", "created_at")
    search_fields = ("reference", "surname", "first_names", "national_id_number", "old_passport_number", "email")
    readonly_fields = ("reference", "applicant", "created_at", "updated_at")
    list_editable = ("status",)
    date_hierarchy = "created_at"
    actions = ["mark_under_review", "mark_ready"]
    inlines = [ApplicationEventInline]
    fieldsets = (
        ("Application", {"fields": ("reference", "applicant", "status", "staff_notes", "biometrics_appointment")}),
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

    def save_model(self, request, obj, form, change):
        old = RenewalApplication.objects.filter(pk=obj.pk).values_list("status", flat=True).first() if change else None
        super().save_model(request, obj, form, change)
        _log_status_change(obj, request.user, old)

    def _bulk_status(self, request, queryset, status):
        for app in queryset:
            old = app.status
            app.status = status
            app.save(update_fields=["status", "updated_at"])
            _log_status_change(app, request.user, old)

    @admin.action(description="Mark selected as Under review")
    def mark_under_review(self, request, queryset):
        self._bulk_status(request, queryset, RenewalApplication.Status.UNDER_REVIEW)

    @admin.action(description="Mark selected as Ready for collection")
    def mark_ready(self, request, queryset):
        self._bulk_status(request, queryset, RenewalApplication.Status.READY)
