import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('billing', '0003_alter_mpesapayment_status'),
        ('jobs', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='mpesapayment',
            name='application',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='mpesa_payments', to='jobs.application'),
        ),
        migrations.AddField(
            model_name='mpesapayment',
            name='payout_status',
            field=models.CharField(blank=True, choices=[('', 'Not a wage payment'), ('sending', 'Sending to worker'), ('paid', 'Sent to worker'), ('failed', 'Could not reach worker')], default='', max_length=10),
        ),
        migrations.AddField(
            model_name='mpesapayment',
            name='payout_receipt',
            field=models.CharField(blank=True, max_length=40),
        ),
        migrations.AddField(
            model_name='mpesapayment',
            name='payout_message',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddConstraint(
            model_name='mpesapayment',
            constraint=models.UniqueConstraint(condition=models.Q(('status__in', ('starting', 'pending'))), fields=('application',), name='mpesa_open_payment_per_application'),
        ),
    ]
