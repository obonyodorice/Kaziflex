
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import connection

from accounts.models import EmployerProfile, User, WorkerProfile
from billing.models import FeeTier, Plan
from core.models import Category
from jobs import services
from jobs.models import Application, Job
from workforce.models import Attendance, WagePayment

CATEGORIES = [
    ("Cleaning", "cleaning", "bi-stars"),
    ("Plumbing", "plumbing", "bi-droplet"),
    ("Construction", "construction", "bi-bricks"),
    ("Loading & Offloading", "loading-offloading", "bi-box-seam"),
    ("Gardening", "gardening", "bi-flower1"),
    ("Event Assistance", "event-assistance", "bi-calendar-event"),
    ("Moving Services", "moving-services", "bi-truck"),
    ("Electrical", "electrical", "bi-lightning-charge"),
    ("Domestic Work", "domestic-work", "bi-house-heart"),
    ("Other Casual Jobs", "other", "bi-tools"),
]

FEE_TIERS = [(1, 2, 100), (3, 5, 200), (6, 10, 350), (11, None, 500)]
PLANS = [
    ("Basic", 299, 10, "Up to 10 job postings a month\nApplicant management\nWorkforce and payment tracking"),
    ("Business", 999, None, "Unlimited job postings\nApplicant management\nWorkforce and payment tracking"),
]

# title, category, location, required, accepted, pay, basis, working hours, starts in (days),
# lasts (calendar days), working days per week, pay schedule
BUSINESS, ONE_TIME = "0700000001", "0700000010"
WORKERS = [("0700000002", "Wanjiku Kamau"), ("0700000003", "Brian Otieno"),
           ("0700000004", "Achieng Atieno"), ("0700000005", "Kiprono Koech")]

# Per employer: two jobs already started (mark attendance) and two upcoming (review applicants).
# employer, title, category, pay, basis, pay schedule, working days, starts in (days), lasts (days)
DEMO_JOBS = [
    (BUSINESS, "Warehouse Loading Team", "loading-offloading", 10, "daily", "weekly", 6, -9, 14),
    (BUSINESS, "Office Cleaning Crew", "cleaning", 60, "weekly", "weekly", 6, -13, 21),
    (BUSINESS, "Stock Count Assistants", "other", 10, "daily", "end", 5, 4, 5),
    (BUSINESS, "Event Setup Ushers", "event-assistance", 10, "daily", "end", 7, 6, 2),
    (ONE_TIME, "Compound Clean-up", "cleaning", 10, "daily", "daily", 7, -4, 6),
    (ONE_TIME, "House Painting Helpers", "construction", 10, "daily", "end", 7, -6, 8),
    (ONE_TIME, "Truck Offloading", "loading-offloading", 10, "daily", "end", 7, 3, 1),
    (ONE_TIME, "Garden Tidy-up", "gardening", 10, "daily", "daily", 7, 5, 2),
]

# Sample jobs made by earlier versions of this command. --reset removes them.
OLD_TITLES = [
    "Warehouse Assistants", "Office Cleaners", "Plumber for Estate Repairs", "Site Labourers",
    "Wedding Event Ushers", "Garden and Lawn Helpers", "House Movers", "Electrician for Shop Wiring",
    "Demo: Site Clearing (weekly pay)", "Demo: Stock Count (paid at end)", "Demo: Compound Clean-up (3 days)",
]


class Command(BaseCommand):
    help = "Creates the starting data KaziFlex needs (and optional demo data)."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="also create demo users and jobs")
        parser.add_argument("--reset", action="store_true", help="with --demo: delete the sample jobs and create them afresh")

    def handle(self, *args, **options):
        for order, (name, slug, icon) in enumerate(CATEGORIES):
            Category.objects.get_or_create(slug=slug, defaults={"name": name, "icon": icon, "sort_order": order})
        if not FeeTier.objects.exists():
            for low, high, fee in FEE_TIERS:
                FeeTier.objects.create(min_workers=low, max_workers=high, fee=fee)
        if not Plan.objects.exists():
            for order, (name, price, jobs, features) in enumerate(PLANS):
                Plan.objects.create(name=name, monthly_price=price, included_jobs=jobs, features=features, sort_order=order)
        self.stdout.write(self.style.SUCCESS("Categories, posting-fee bands and plans are ready."))
        if not options["demo"]:
            self.stdout.write(self.style.WARNING("No demo users or jobs were created. To add them: python manage.py seed_kaziflex --demo"))
            return
        if options["reset"]:
            self.remove_sample_jobs()
        self.create_demo()
        self.report()

    def remove_sample_jobs(self):
        titles = OLD_TITLES + [job[1] for job in DEMO_JOBS]
        jobs = Job.objects.filter(employer__user__phone__in=[BUSINESS, ONE_TIME], title__in=titles)
        # M-Pesa records are never deleted, so a job that has any is kept.
        keep = set(jobs.filter(mpesa_payments__isnull=False).values_list("pk", flat=True))
        keep |= set(jobs.filter(applications__mpesa_payments__isnull=False).values_list("pk", flat=True))
        for job in jobs.exclude(pk__in=keep):
            job.delete()
        if keep:
            self.stdout.write(self.style.WARNING(f"Kept {len(keep)} sample job(s) that have M-Pesa payment records."))

    def demo_user(self, phone, name, role):
        user, created = User.objects.get_or_create(phone=phone, defaults={
            "username": phone, "first_name": name, "role": role, "is_verified": True})
        if created:
            user.set_password("demo1234")
            user.save()
        return user

    def create_demo(self):
        """Adds any missing sample job. Existing ones are left as they are."""
        business, _ = EmployerProfile.objects.get_or_create(
            user=self.demo_user(BUSINESS, "Grace Mwangi", User.Role.EMPLOYER),
            defaults={"business_name": "Mwangi Logistics Ltd", "location": "Industrial Area, Nairobi"})
        one_time, _ = EmployerProfile.objects.get_or_create(
            user=self.demo_user(ONE_TIME, "Peter Njoroge", User.Role.EMPLOYER),
            defaults={"employer_type": EmployerProfile.Type.ONE_TIME, "location": "Kitengela, Kajiado"})
        workers = [WorkerProfile.objects.get_or_create(
            user=self.demo_user(phone, name, User.Role.WORKER), defaults={"location": "Nairobi"})[0]
            for phone, name in WORKERS]

        today = timezone.localdate()
        for phone, title, slug, pay, basis, schedule, work_days, starts, length in DEMO_JOBS:
            employer = business if phone == BUSINESS else one_time
            if Job.objects.filter(employer=employer, title=title).exists():
                continue
            start = today + timedelta(days=starts)
            started = starts < 0
            job = Job.objects.create(
                employer=employer, category=Category.objects.get(slug=slug), title=title, location=employer.location,
                description=f"Sample job for testing: {title.lower()}.", working_hours="8:00 AM - 5:00 PM",
                workers_required=2 if started else 3, workers_recruited=2 if started else 0,
                pay_amount=pay, pay_basis=basis, pay_schedule=schedule, work_days=work_days,
                job_date=start, end_date=start + timedelta(days=length - 1) if length > 1 else None,
                application_deadline=min(start, today + timedelta(days=1)),
                status=Job.Status.IN_PROGRESS if started else Job.Status.OPEN, published_at=timezone.now())
            if not started:
                for worker in workers[:2]:
                    services.apply_to_job(job, worker)
                continue
            # First worker: two days present, one absent, one day's pay given. The rest is unmarked.
            # Second worker: nothing marked yet, ready for you to test.
            first, _second = [Application.objects.create(job=job, worker=worker, status=Application.Status.ACCEPTED,
                                                         decided_at=timezone.now()) for worker in workers[:2]]
            days = (start + timedelta(days=i) for i in range(-starts))
            for day, present in zip((d for d in days if d == start or d.isoweekday() <= work_days), [True, True, False]):
                Attendance.objects.create(application=first, date=day, present=present)
            WagePayment.objects.create(application=first, amount=Decimal(10), note="Demo part payment")

    def report(self):
        self.stdout.write(f"Database: {connection.settings_dict['NAME']}")
        today = timezone.localdate()
        for phone, kind in [(BUSINESS, "business"), (ONE_TIME, "one-time")]:
            jobs = Job.objects.filter(employer__user__phone=phone)
            self.stdout.write(f"  {phone} ({kind}): {jobs.count()} jobs, "
                              f"{jobs.filter(job_date__lt=today).count()} started, {jobs.filter(job_date__gt=today).count()} upcoming")
        if Job.objects.filter(employer__user__phone__in=[BUSINESS, ONE_TIME], title__in=OLD_TITLES).exists():
            self.stdout.write(self.style.WARNING("Old sample jobs are still there. To replace them: python manage.py seed_kaziflex --demo --reset"))
        self.stdout.write(self.style.SUCCESS("Demo ready. Log in as an employer above, password: demo1234"))
