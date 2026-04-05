from unittest.mock import patch, MagicMock
from django.test import TestCase
from hero_app.tasks.chouseisan import import_availability, normalize_member, remove_day_of_week
from hero_app.models.assignment import JobTable, Job, Availability
from ..factories import MemberFactory, ManagerFactory

SAMPLE_CSV = """タイトル,説明

,田中太郎,佐藤花子
04/01(火) 12:00〜,◯,△
04/01(火) 18:00〜,×,◯
,
"""


class NormalizeMemberTests(TestCase):
    def test_removes_fullwidth_space(self):
        self.assertEqual(normalize_member("田中　太郎"), "田中太郎")

    def test_removes_halfwidth_space(self):
        self.assertEqual(normalize_member("田中 太郎"), "田中太郎")

    def test_empty_string(self):
        self.assertEqual(normalize_member(""), "")


class RemoveDayOfWeekTests(TestCase):
    def test_removes_parenthesized_day(self):
        self.assertEqual(remove_day_of_week("04/01(火) 12:00〜"), "04/01 12:00〜")

    def test_no_parentheses(self):
        self.assertEqual(remove_day_of_week("04/01 12:00〜"), "04/01 12:00〜")


class ImportAvailabilityTests(TestCase):
    def setUp(self):
        self.manager = ManagerFactory()
        MemberFactory(name="田中太郎", group=self.manager.group)
        MemberFactory(name="佐藤花子", group=self.manager.group)

    @patch("hero_app.tasks.chouseisan.requests.get")
    def test_creates_job_table_and_availabilities(self, mock_get):
        mock_response = MagicMock()
        mock_response.text = SAMPLE_CSV
        mock_get.return_value = mock_response

        result = import_availability("https://example.com/csv", str(self.manager.id))

        self.assertTrue(result)
        self.assertEqual(JobTable.objects.count(), 1)
        self.assertEqual(Job.objects.count(), 2)
        # 田中: ◯, × → CAN_WORK と CANNOT_WORK
        # 佐藤: △, ◯ → NOT_CANNOT_WORK と CAN_WORK
        self.assertEqual(Availability.objects.count(), 4)

    @patch("hero_app.tasks.chouseisan.requests.get")
    def test_returns_false_on_request_error(self, mock_get):
        import requests
        mock_get.side_effect = requests.RequestException()

        result = import_availability("https://example.com/csv", str(self.manager.id))

        self.assertFalse(result)
        self.assertEqual(JobTable.objects.count(), 0)
