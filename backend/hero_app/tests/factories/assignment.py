from datetime import datetime, date, timedelta
from django.utils import timezone

import factory
from factory.django import DjangoModelFactory

from hero_app.models.assignment import (
    Member,
    JobTable,
    Job,
    SubJob,
    Assignment,
    Availability,
)
from .user import GroupFactory, DepartmentFactory, ManagerFactory


class MemberFactory(DjangoModelFactory):
    class Meta:
        model = Member

    name = factory.Sequence(lambda n: f"member{n}")
    group = factory.SubFactory(GroupFactory)


class JobTableFactory(DjangoModelFactory):
    class Meta:
        model = JobTable

    name = factory.Sequence(lambda n: f"jobtable{n}")
    created_by = factory.SubFactory(ManagerFactory)
    start_date = date(2025, 1, 1)
    end_date = date(2025, 1, 10)
    group = factory.SubFactory(GroupFactory)
    department = factory.SubFactory(DepartmentFactory)


class SubJobFactory(DjangoModelFactory):
    class Meta:
        model = SubJob


class JobFactory(DjangoModelFactory):
    class Meta:
        model = Job

    class Params:
        seq_n = factory.Sequence(lambda n: n)
        time_offset = timedelta(hours=12)

    job_table = factory.SubFactory(JobTableFactory)
    name = factory.Sequence(lambda n: f"job{n}")
    required_member_count = 1
    start_datetime = factory.LazyAttribute(
        lambda obj: timezone.make_aware(
            datetime.combine(obj.job_table.start_date, datetime.min.time())
            + obj.time_offset * obj.seq_n
        )
    )
    end_datetime = factory.LazyAttribute(
        lambda obj: timezone.make_aware(
            datetime.combine(obj.job_table.start_date, datetime.min.time())
            + obj.time_offset * (obj.seq_n + 1)
            - timedelta(minutes=1)
        )
    )
    sub_job = factory.SubFactory(SubJobFactory)


class AvailabilityFactory(DjangoModelFactory):
    class Meta:
        model = Availability

    member = factory.SubFactory(MemberFactory)
    job = factory.SubFactory(JobFactory)
    status = Availability.Status.CAN_WORK


class AssignmentFactory(DjangoModelFactory):
    class Meta:
        model = Assignment

    member = factory.SubFactory(MemberFactory)
    job = factory.SubFactory(JobFactory)
