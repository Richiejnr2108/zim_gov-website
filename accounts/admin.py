from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from .models import Profile

User = get_user_model()


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False


admin.site.unregister(User)


@admin.register(User)
class CitizenUserAdmin(UserAdmin):
    inlines = [ProfileInline]
    list_display = ("email", "first_name", "last_name", "is_staff", "last_login", "date_joined")
    search_fields = ("email", "username", "first_name", "last_name", "profile__national_id_number")
