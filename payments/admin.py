from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("reference", "application", "amount", "currency", "provider", "status", "created_at", "paid_at")
    list_filter = ("status", "provider", "created_at")
    search_fields = ("reference", "provider_reference", "application__reference", "user__email")
    readonly_fields = [f.name for f in Payment._meta.fields]

    # Payments are only changed by the gateway, never by hand.
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
