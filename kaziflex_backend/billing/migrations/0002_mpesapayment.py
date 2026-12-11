import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('billing', '0001_initial'),
        ('jobs', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='MpesaPayment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('callback_token', models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=8)),
                ('phone', models.CharField(max_length=12)),
                ('status', models.CharField(choices=[('starting', 'Waiting for M-Pesa'), ('pending', 'Waiting for confirmation'), ('succeeded', 'Paid'), ('failed', 'Payment failed')], default='starting', max_length=10)),
                ('checkout_id', models.CharField(blank=True, max_length=100, null=True, unique=True)),
                ('merchant_id', models.CharField(blank=True, max_length=100)),
                ('receipt', models.CharField(blank=True, max_length=40)),
                ('message', models.CharField(blank=True, max_length=255)),
                ('checked_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('job', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='mpesa_payments', to='jobs.job')),
                ('subscription', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='mpesa_payments', to='billing.subscription')),
            ],
            options={
                'ordering': ['-created_at'],
                'constraints': [models.UniqueConstraint(condition=models.Q(('status__in', ('starting', 'pending', 'succeeded'))), fields=('job',), name='mpesa_payment_per_job'), models.UniqueConstraint(condition=models.Q(('status__in', ('starting', 'pending', 'succeeded'))), fields=('subscription',), name='mpesa_payment_per_subscription')],
            },
        ),
    ]
