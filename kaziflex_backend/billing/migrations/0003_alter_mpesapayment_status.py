from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('billing', '0002_mpesapayment'),
    ]

    operations = [
        migrations.AlterField(
            model_name='mpesapayment',
            name='status',
            field=models.CharField(choices=[('starting', 'Waiting for M-Pesa'), ('pending', 'Waiting for confirmation'), ('succeeded', 'Paid'), ('failed', 'Payment failed'), ('superseded', 'Replaced sandbox attempt')], default='starting', max_length=10),
        ),
    ]
