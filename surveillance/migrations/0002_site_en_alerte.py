from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("surveillance", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="site",
            name="en_alerte",
            field=models.BooleanField(default=False, editable=False, verbose_name="en alerte"),
        ),
    ]
