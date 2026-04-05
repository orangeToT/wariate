from datetime import datetime
from django.utils.timezone import make_aware
from django.conf import settings

from hero_app.models.assignment import Member, ExtraAssignmentCount


def get_priority():
    return settings.PRIORITY


def get_member_count(member_id: int) -> int:
    member = Member.objects.get(id=member_id)
    return (
        member.assignment.filter(
            job__start_datetime__gte=make_aware(datetime(2025, 4, 1))
        ).count()
        + ExtraAssignmentCount.objects.get_or_create(member=member)[0].extra_count
    )
