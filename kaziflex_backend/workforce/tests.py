from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from jobs.models import Application, Job
from workforce.models import Attendance
from workforce.services import application_money


class MultiDayWageTests(TestCase):
    def setUp(self):
        for _ in range(2):  # the seed must be safe to run twice
            call_command("seed_kaziflex", demo=True, stdout=StringIO())

    def test_weekly_pay_is_shared_across_working_days(self):
        application = Application.objects.filter(job__pay_basis="weekly").first()
        application.attendance_records.all().delete()
        start = timezone.localdate() - timedelta(days=20)
        for i, expected in enumerate([600, 1200, 1800, 2400, 3000, 3600]):
            Attendance.objects.create(application=application, date=start + timedelta(days=i))
            self.assertEqual(application_money(Application.objects.get(pk=application.pk))["earned"], expected)

    def test_demo_has_four_jobs_per_employer_two_of_them_started(self):
        today = timezone.localdate()
        for phone in ["0700000001", "0700000010"]:
            jobs = Job.objects.filter(employer__user__phone=phone)
            self.assertEqual((jobs.count(), jobs.filter(job_date__lt=today).count()), (4, 2))
        for application in Application.objects.filter(status="accepted"):
            self.assertGreaterEqual(application_money(application)["balance"], 0)

    def test_reset_recreates_the_same_eight_jobs(self):
        call_command("seed_kaziflex", demo=True, reset=True, stdout=StringIO())
        self.assertEqual(Job.objects.count(), 8)
