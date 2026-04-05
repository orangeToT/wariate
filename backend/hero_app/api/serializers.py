from rest_framework import serializers
from hero_app.models.assignment import (
    Member,
    JobTable,
    Job,
    Availability,
    Assignment,
)
from hero_app.models.user import Group, Department


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ["id", "name"]


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name"]


class MemberSerializer(serializers.ModelSerializer):
    group = GroupSerializer(read_only=True)

    class Meta:
        model = Member
        fields = ["id", "name", "group"]


class AssignmentSerializer(serializers.ModelSerializer):
    member = MemberSerializer(read_only=True)

    class Meta:
        model = Assignment
        fields = ["id", "member", "assigned_at"]


class AvailabilitySerializer(serializers.ModelSerializer):
    member = MemberSerializer(read_only=True)

    class Meta:
        model = Availability
        fields = ["id", "member", "status"]


class JobSerializer(serializers.ModelSerializer):
    assignments = AssignmentSerializer(source="assignment", many=True, read_only=True)
    availabilities = AvailabilitySerializer(
        source="availability", many=True, read_only=True
    )

    class Meta:
        model = Job
        fields = [
            "id",
            "name",
            "required_member_count",
            "start_datetime",
            "end_datetime",
            "sub_job",
            "assignments",
            "availabilities",
        ]


class JobTableSerializer(serializers.ModelSerializer):
    jobs = JobSerializer(source="job", many=True, read_only=True)

    class Meta:
        model = JobTable
        fields = [
            "id",
            "name",
            "start_date",
            "end_date",
            "is_active",
            "group",
            "department",
            "jobs",
        ]


class JobTableCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobTable
        fields = ["name", "start_date", "end_date", "is_active", "group", "department"]
