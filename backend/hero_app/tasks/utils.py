from django.conf import settings
from django.utils.timezone import make_aware
from datetime import datetime

from hero_app.models.assignment import Member, ExtraAssignmentCount


def get_priority():
    return settings.PRIORITY


def get_member_count(member_id: int) -> int:
    member = Member.objects.get(id=member_id)
    base_dt = make_aware(
        datetime.combine(settings.ASSIGNMENT_BASE_DATE, datetime.min.time())
    )
    return (
        member.assignment.filter(job__start_datetime__gte=base_dt).count()
        + ExtraAssignmentCount.objects.get_or_create(member=member)[0].extra_count
    )
