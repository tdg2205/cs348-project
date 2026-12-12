from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('parks', '0001_initial'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='park',
            index=models.Index(fields=['established'], name='park_established_idx'),
        ),
        migrations.AddIndex(
            model_name='park',
            index=models.Index(fields=['entrance_fee'], name='park_fee_idx'),
        ),
        migrations.AddIndex(
            model_name='park',
            index=models.Index(fields=['size'], name='park_size_idx'),
        ),
        migrations.AddIndex(
            model_name='park',
            index=models.Index(fields=['name'], name='park_name_idx'),
        ),
        migrations.AddIndex(
            model_name='parkfeature',
            index=models.Index(fields=['feature_type', 'park'], name='feature_type_park_idx'),
        ),
        migrations.AddIndex(
            model_name='parkstate',
            index=models.Index(fields=['state', 'park'], name='parkstate__idx'),
        ),
    ]
