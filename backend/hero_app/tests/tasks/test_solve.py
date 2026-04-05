from django.test import TestCase
from hero_app.tasks.solve import solve
from hero_app.models.assignment import Assignment, Availability
from ..factories import (
    JobTableFactory,
    JobFactory,
    MemberFactory,
    AvailabilityFactory,
)


class SolveTests(TestCase):
    def test_solve_creates_assignments(self):
        """solve() が Assignment レコードを作成する"""
        job_table = JobTableFactory()
        member = MemberFactory(group=job_table.group)
        job = JobFactory(job_table=job_table, sub_job=None, required_member_count=1)
        AvailabilityFactory(member=member, job=job, status=Availability.Status.CAN_WORK)

        result = solve(str(job_table.id))

        self.assertTrue(result)
        self.assertEqual(Assignment.objects.filter(job=job).count(), 1)
        self.assertEqual(Assignment.objects.get(job=job).member, member)

    def test_solve_returns_false_when_no_available_members(self):
        """割り当て可能なメンバーがいない場合 False を返す"""
        job_table = JobTableFactory()
        JobFactory(job_table=job_table, sub_job=None, required_member_count=1)
        # Availability を作成しない

        result = solve(str(job_table.id))

        self.assertFalse(result)
        self.assertEqual(Assignment.objects.count(), 0)

    def test_solve_distributes_load_evenly(self):
        """複数メンバーがいる場合、割り当てが分散される"""
        job_table = JobTableFactory()
        members = MemberFactory.create_batch(3, group=job_table.group)
        jobs = JobFactory.create_batch(3, job_table=job_table, sub_job=None, required_member_count=1)
        for member in members:
            for job in jobs:
                AvailabilityFactory(member=member, job=job, status=Availability.Status.CAN_WORK)

        result = solve(str(job_table.id))

        self.assertTrue(result)
        self.assertEqual(Assignment.objects.count(), 3)
        # 各メンバーに 1 件ずつ割り当て
        for member in members:
            self.assertEqual(Assignment.objects.filter(member=member).count(), 1)
