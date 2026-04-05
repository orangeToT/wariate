from django.test import TestCase
from hero_app.tasks.assignment import delete_all_assignment
from hero_app.models.assignment import Assignment
from ..factories import (
    JobTableFactory,
    JobFactory,
    MemberFactory,
    AssignmentFactory,
)


class DeleteAllAssignmentTests(TestCase):
    def test_deletes_all_assignments_for_table(self):
        job_table = JobTableFactory()
        member = MemberFactory()
        job1 = JobFactory(job_table=job_table, sub_job=None)
        job2 = JobFactory(job_table=job_table, sub_job=None)
        AssignmentFactory(job=job1, member=member)
        AssignmentFactory(job=job2, member=MemberFactory())

        delete_all_assignment(str(job_table.id))

        self.assertEqual(Assignment.objects.filter(job__job_table=job_table).count(), 0)

    def test_does_not_delete_other_tables_assignments(self):
        job_table1 = JobTableFactory()
        job_table2 = JobTableFactory()
        job1 = JobFactory(job_table=job_table1, sub_job=None)
        job2 = JobFactory(job_table=job_table2, sub_job=None)
        AssignmentFactory(job=job1, member=MemberFactory())
        AssignmentFactory(job=job2, member=MemberFactory())

        delete_all_assignment(str(job_table1.id))

        self.assertEqual(Assignment.objects.filter(job__job_table=job_table1).count(), 0)
        self.assertEqual(Assignment.objects.filter(job__job_table=job_table2).count(), 1)
