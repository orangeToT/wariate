import re
import requests
from datetime import date, datetime
from django.db import transaction
from django.utils.timezone import make_aware

from hero_app.models.assignment import JobTable, Job, Member, Availability
from hero_app.models.user import Manager


def remove_day_of_week(date_str: str) -> str:
    if "(" in date_str and ")" in date_str:
        start = date_str.index("(")
        end = date_str.index(")")
        return date_str[:start] + date_str[end + 1 :]
    return date_str


def _parse_job_datetime(job_str: str) -> datetime:
    cleaned = remove_day_of_week(job_str).split("〜")[0].strip()
    m = re.match(r"(\d{1,2})/(\d{1,2})\s+(\d{1,2}):(\d{2})", cleaned)
    if not m:
        raise ValueError(f"日時の解析に失敗しました: {job_str!r}")
    month, day, hour, minute = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
    return datetime(date.today().year, month, day, hour, minute)


def normalize_member(name: str) -> str:
    return name.replace("　", "").replace(" ", "").upper()


@transaction.atomic
def import_availability(url: str, execution_user_id: str):
    execution_user = Manager.objects.get(id=execution_user_id)
    try:
        response = requests.get(url)
    except requests.RequestException:
        return False

    data_str = response.text
    data_str_notitle = data_str[data_str.index("\n\n") + 2 :]
    data_with_comments = [i.split(",") for i in data_str_notitle.split("\n")]
    data = data_with_comments[:-2]  # Remove comments and last empty line
    members = data.pop(0)[1:]
    jobs = [row.pop(0) for row in data]

    jt = JobTable.objects.create(
        name=f"Chouseisan Import {date.today()}",
        created_by=execution_user,
        start_date=date.today(),
        end_date=None,
        group=execution_user.group,
        department=execution_user.department,
    )
    for i, job in enumerate(jobs):
        job_obj = Job.objects.create(
            job_table=jt,
            name=job,
            start_datetime=make_aware(_parse_job_datetime(job)),
            required_member_count=1,
        )
        for j, member in enumerate(members):
            normalized = normalize_member(member)
            try:
                member_obj = Member.objects.get(name=normalized)
            except Member.DoesNotExist:
                raise Member.DoesNotExist(f"メンバーが見つかりません: {normalized!r}")
            status_str = data[i][j]
            if status_str == "◯":
                status = Availability.Status.CAN_WORK
            elif status_str == "△":
                status = Availability.Status.NOT_CANNOT_WORK
            elif status_str == "×":
                status = Availability.Status.CANNOT_WORK
            else:
                continue
            Availability.objects.create(
                member=member_obj,
                job=job_obj,
                status=status,
            )
    return True
