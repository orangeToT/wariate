from django.contrib import admin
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
        Manager,
        Group,
        Department,
        ExtraAssignmentCount,
    ]
)


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    ordering = ["job__start_datetime"]
