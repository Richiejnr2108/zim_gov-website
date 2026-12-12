from django.apps import AppConfig
from django.db.models.signals import post_migrate


def ensure_roles(sender, **kwargs):
    """Create the 'Passport Officers' role with exactly the permissions officers need.

    Add staff to this group in /admin/ (Users -> Groups). Officers can view and
    update applications and see payments, but can't delete records or manage users.
    """
    from django.contrib.auth.models import Group, Permission

    from .models import OFFICER_GROUP

    wanted = [
        ("passports", "view_renewalapplication"),
        ("passports", "change_renewalapplication"),
        ("passports", "view_passportoffice"),
        ("payments", "view_payment"),
    ]
    perms = [
        p for app, code in wanted
        for p in Permission.objects.filter(content_type__app_label=app, codename=code)
    ]
    if len(perms) < len(wanted):
        return  # not all apps migrated yet; runs again after the next migrate
    group, _ = Group.objects.get_or_create(name=OFFICER_GROUP)
    group.permissions.add(*perms)


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Citizen accounts"

    def ready(self):
        # Not limited to sender=self: payments' permissions only exist after its own migrate.
        post_migrate.connect(ensure_roles, dispatch_uid="accounts.ensure_roles")
