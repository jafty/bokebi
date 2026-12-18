from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("surveys", "0002_surveycreationreceipt_workplacesurveyrecord_and_more"),
    ]

    operations = [
        # Keep the physical tables pending a separate retention review.
        migrations.SeparateDatabaseAndState(state_operations=[
            migrations.DeleteModel(name="VoteReceipt"),
            migrations.DeleteModel(name="WorkplaceSurveyRecord"),
            migrations.DeleteModel(name="SurveyCreationReceipt"),
        ]),
    ]
