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
    pass


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    ordering = ["job__start_datetime"]
