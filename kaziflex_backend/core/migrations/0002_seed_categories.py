from django.db import migrations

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

# PLACEHOLDER prices. Change them in the Django admin.
FEE_TIERS = [(1, 2, 100), (3, 5, 200), (6, 10, 350), (11, None, 500)]
PLANS = [
    ("Basic", 299, 10, "Up to 10 job postings a month\nApplicant management\nWorkforce and payment tracking"),
    ("Business", 999, None, "Unlimited job postings\nApplicant management\nWorkforce and payment tracking"),
]


def seed(apps, schema_editor):
    Category = apps.get_model("core", "Category")
    FeeTier = apps.get_model("billing", "FeeTier")
    Plan = apps.get_model("billing", "Plan")

    for order, (name, slug, icon) in enumerate(CATEGORIES):
        Category.objects.get_or_create(slug=slug, defaults={"name": name, "icon": icon, "sort_order": order})
    if not FeeTier.objects.exists():
        for low, high, fee in FEE_TIERS:
            FeeTier.objects.create(min_workers=low, max_workers=high, fee=fee)
    if not Plan.objects.exists():
        for order, (name, price, jobs, features) in enumerate(PLANS):
            Plan.objects.create(name=name, monthly_price=price, included_jobs=jobs, features=features, sort_order=order)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_initial"),
        ("billing", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]