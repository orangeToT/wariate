import csv
from datetime import datetime

from hero_app.models.assignment import JobTable, Job, Member, Availability
from hero_app.models.user import Group, Department, Manager


jt = JobTable.objects.create(
    name="CSV",
    created_by=Manager.objects.all()[0],
    group=Group.objects.all()[0],
    department=Department.objects.all()[0],
    start_date=datetime(2025, 11, 18).date(),
    end_date=datetime(2025, 11, 19).date(),
)
with open("chouseisan.csv", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        if not row["日程"]:
            continue
        job = Job.objects.create(
            job_table=jt,
            name=row["日程"],
            start_datetime=datetime.strptime(row["日程"], "%m/%d() %H:%M〜").replace(
                year=2025
            ),
            required_member_count=1,
        )
        for member in Member.objects.all():
            status_str = row.get(member.name)
            if status_str == "◯":
                status = Availability.Status.CAN_WORK
            elif status_str == "△":
                status = Availability.Status.NOT_CANNOT_WORK
            elif status_str == "×":
                status = Availability.Status.CANNOT_WORK
            else:
                continue
            Availability.objects.create(
                member=member,
                job=job,
                status=status,
            )
