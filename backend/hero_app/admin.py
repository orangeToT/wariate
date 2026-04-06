from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    Member,
    JobTable,
    Job,
    SubJob,
    Availability,
    Assignment,
    Manager,
    Group,
    Department,
    ExtraAssignmentCount,
)

# Register your models here.
admin.site.register(
    [
        Member,
        JobTable,
        Job,
        SubJob,
        Availability,
        # Assignment,
        Group,
        Department,
        ExtraAssignmentCount,
    ]
)


@admin.register(Manager)
class ManagerAdmin(UserAdmin):
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("所属", {"fields": ("group", "department")}),
        ("権限", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("日時", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("username", "password1", "password2", "group", "department"),
        }),
    )


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    ordering = ["job__start_datetime"]
