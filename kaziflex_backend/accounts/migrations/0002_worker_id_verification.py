import accounts.storage
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='workerprofile',
            name='id_photo',
            field=models.ImageField(blank=True, storage=accounts.storage.private_storage, upload_to='worker_ids/', verbose_name='Photo of the front of the National ID'),
        ),
        migrations.AddField(
            model_name='workerprofile',
            name='id_status',
            field=models.CharField(choices=[('none', 'No ID sent'), ('pending', 'Waiting for review'), ('approved', 'Approved'), ('rejected', 'Not accepted')], default='none', max_length=10),
        ),
        migrations.AddField(
            model_name='workerprofile',
            name='id_note',
            field=models.CharField(blank=True, max_length=200, verbose_name='Reason if the ID was not accepted'),
        ),
    ]
