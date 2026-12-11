from django.db import migrations, models
from django.db.models import F


def backfill(apps, schema_editor):
    apps.get_model("billing", "MpesaPayment").objects.filter(payout_status="sending").update(payout_started_at=F("created_at"))


class Migration(migrations.Migration):

    dependencies = [
        ("billing", "0004_wage_payouts"),
    ]

    operations = [
        migrations.AddField(
            model_name="mpesapayment",
            name="payout_started_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(backfill, migrations.RunPython.noop),
    ]
