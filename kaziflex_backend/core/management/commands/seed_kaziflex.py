"""python manage.py seed_kaziflex          -> job categories, posting-fee bands and subscription plans
   python manage.py seed_kaziflex --demo   -> the same, plus clearly-labelled DEMO users and jobs for development"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import EmployerProfile, User, WorkerProfile
from billing.models import FeeTier, Plan
from core.models import Category
from jobs import services
from jobs.models import Job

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

# PLACEHOLDER prices. Change them in the Django admin (Billing > Fee tiers / Plans) to your real prices.
FEE_TIERS = [(1, 2, 100), (3, 5, 200), (6, 10, 350), (11, None, 500)]
PLANS = [
    ("Basic", 299, 10, "Up to 10 job postings a month\nApplicant management\nWorkforce and payment tracking"),
    ("Business", 999, None, "Unlimited job postings\nApplicant management\nWorkforce and payment tracking"),
]

# (title, category slug, location, workers needed, accepted, pay, basis, hours, days from today)
DEMO_JOBS = [
    ("Warehouse Assistants", "loading-offloading", "Changamwe, Mombasa", 5, 3, 150, "hourly", "8:00 AM - 5:00 PM", 4),
    ("Office Cleaners", "cleaning", "Westlands, Nairobi", 3, 0, 800, "daily", "7:00 AM - 3:00 PM", 5),
    ("Plumber for Estate Repairs", "plumbing", "Milimani, Kisumu", 1, 0, 1500, "daily", "8:00 AM - 4:00 PM", 6),
    ("Site Labourers", "construction", "Section 58, Nakuru", 4, 3, 900, "daily", "7:00 AM - 5:00 PM", 3),
    ("Wedding Event Ushers", "event-assistance", "Karen, Nairobi", 2, 2, 1000, "daily", "9:00 AM - 6:00 PM", 7),
    ("Garden and Lawn Helpers", "gardening", "Nyali, Mombasa", 2, 0, 700, "daily", "8:00 AM - 2:00 PM", 5),
    ("House Movers", "moving-services", "Pioneer, Eldoret", 3, 0, 1200, "daily", "6:00 AM - 2:00 PM", 8),
    ("Electrician for Shop Wiring", "electrical", "Thika Town, Thika", 1, 0, 1800, "daily", "9:00 AM - 3:00 PM", 9),
]


class Command(BaseCommand):
    help = "Creates the starting data KaziFlex needs (and optional demo data)."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="also create demo users and jobs")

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
        if options["demo"]:
            self.create_demo()

    def create_demo(self):
        if User.objects.filter(phone="0700000001").exists():
            self.stdout.write("Demo data already exists.")
            return
        employer_user = User(username="0700000001", phone="0700000001", first_name="Demo Employer",
                             role=User.Role.EMPLOYER, is_verified=True)
        employer_user.set_password("demo1234")
        employer_user.save()
        employer = EmployerProfile.objects.create(user=employer_user, business_name="Demo Logistics Ltd (sample)",
                                                  location="Industrial Area, Nairobi")
        workers = []
        for number, name in enumerate(["Demo Worker One", "Demo Worker Two", "Demo Worker Three", "Demo Worker Four"], start=2):
            phone = f"07000000{number:02d}"
            user = User(username=phone, phone=phone, first_name=name, role=User.Role.WORKER, is_verified=number % 2 == 0)
            user.set_password("demo1234")
            user.save()
            workers.append(WorkerProfile.objects.create(user=user, location="Mombasa", experience_years=number))

        today = timezone.localdate()
        for title, slug, location, required, accepted, pay, basis, hours, days in DEMO_JOBS:
            job_date = today + timedelta(days=days)
            job = Job.objects.create(
                employer=employer, category=Category.objects.get(slug=slug), title=title, location=location,
                description=f"Sample job for development: {title.lower()} needed in {location}.",
                requirements="Reliable, on time and able to work as part of a team.",
                workers_required=required, pay_amount=pay, pay_basis=basis, working_hours=hours,
                job_date=job_date, application_deadline=job_date - timedelta(days=1),
                status=Job.Status.OPEN, published_at=timezone.now())
            # Use the real service code so the OPEN / ALMOST FULL / FULL statuses are produced by the real rules.
            for worker in workers[:accepted]:
                application = services.apply_to_job(job, worker)
                services.decide_application(application, "accept")
        self.stdout.write(self.style.SUCCESS(
            "Demo data created. Log in with phone 0700000001 (employer) or 0700000002 (worker), password: demo1234"))
