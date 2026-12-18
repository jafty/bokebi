from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("contacts", "0004_helprequestrecord_delete_contactrequestrecord"),
    ]

    operations = [
        # Preserve historical values. New inserts omit both columns entirely.
        migrations.AlterField(
            model_name="helprequestrecord", name="survey_id",
            field=models.CharField(max_length=32, db_index=True, null=True),
        ),
        migrations.AlterField(
            model_name="helprequestrecord", name="from_survey",
            field=models.BooleanField(null=True),
        ),
        migrations.SeparateDatabaseAndState(state_operations=[
            migrations.RemoveField(model_name="helprequestrecord", name="survey_id"),
            migrations.RemoveField(model_name="helprequestrecord", name="from_survey"),
        ]),
    ]
