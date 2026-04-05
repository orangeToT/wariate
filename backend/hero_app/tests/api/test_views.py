from django.test import TestCase
from rest_framework.test import APIClient

from hero_app.tests.factories import (
    ManagerFactory,
    JobTableFactory,
    JobFactory,
    MemberFactory,
    AvailabilityFactory,
)
from hero_app.models.assignment import Availability


class JWTAuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.manager = ManagerFactory(username="testuser")
        self.manager.set_password("testpass")
        self.manager.save()

    def test_obtain_token(self):
        res = self.client.post(
            "/api/token/",
            {"username": "testuser", "password": "testpass"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)

    def test_unauthenticated_request_returns_401(self):
        res = self.client.get("/api/job-tables/")
        self.assertEqual(res.status_code, 401)


class JobTableViewSetTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.manager = ManagerFactory(username="manager1")
        self.manager.set_password("pass")
        self.manager.save()
        res = self.client.post(
            "/api/token/",
            {"username": "manager1", "password": "pass"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        self.job_table = JobTableFactory(
            created_by=self.manager,
            group=self.manager.group,
            department=self.manager.department,
        )

    def test_list_returns_own_job_tables(self):
        res = self.client.get("/api/job-tables/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["id"], str(self.job_table.id))

    def test_retrieve_includes_jobs(self):
        job = JobFactory(job_table=self.job_table, sub_job=None)
        res = self.client.get(f"/api/job-tables/{self.job_table.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data["jobs"]), 1)
        self.assertEqual(res.data["jobs"][0]["id"], job.id)

    def test_solve_returns_solved(self):
        member = MemberFactory(group=self.job_table.group)
        job = JobFactory(
            job_table=self.job_table, sub_job=None, required_member_count=1
        )
        AvailabilityFactory(member=member, job=job, status=Availability.Status.CAN_WORK)
        res = self.client.post(f"/api/job-tables/{self.job_table.id}/solve/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "solved")

    def test_reset_assignments_returns_reset(self):
        res = self.client.post(
            f"/api/job-tables/{self.job_table.id}/assignments/reset/"
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "reset")

    def test_superuser_can_see_all_job_tables(self):
        superuser = ManagerFactory(username="super", is_superuser=True)
        superuser.set_password("superpass")
        superuser.save()
        token_res = self.client.post(
            "/api/token/",
            {"username": "super", "password": "superpass"},
            format="json",
        )
        super_client = APIClient()
        super_client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token_res.data['access']}"
        )
        res = super_client.get("/api/job-tables/")
        self.assertEqual(res.status_code, 200)
        ids = [item["id"] for item in res.data]
        self.assertIn(str(self.job_table.id), ids)


class MemberViewSetTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.manager = ManagerFactory(username="manager2")
        self.manager.set_password("pass")
        self.manager.save()
        res = self.client.post(
            "/api/token/",
            {"username": "manager2", "password": "pass"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")

    def test_list_returns_members_in_same_group(self):
        member = MemberFactory(group=self.manager.group)
        MemberFactory()  # 別グループ
        res = self.client.get("/api/members/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["id"], member.id)

    def test_import_members_creates_members(self):
        res = self.client.post(
            "/api/members/import_members/",
            {"name_list": "田中太郎\n佐藤花子"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(len(res.data), 2)
