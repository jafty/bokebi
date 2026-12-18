from datetime import datetime, timezone

from uuid import uuid4

import pytest
from django.db import connections
from django.db.migrations.executor import MigrationExecutor

pytestmark = pytest.mark.django_db(transaction=True, databases=["default", "contacts"])


@pytest.mark.parametrize(
    "alias, app, previous, current, model_name, values",
    [
        (
            "default", "surveys", "0001_initial",
            "0002_surveycreationreceipt_workplacesurveyrecord_and_more", "SurveyRecord",
            {
                "public_id": "legacy-poll", "team_name": "Legacy team", "deletion_key_hash": "hash",
                "created_at": datetime(2026, 11, 20, tzinfo=timezone.utc),
            },
        ),
        (
            "contacts", "contacts", "0003_contactrequestrecord_group_label",
            "0004_helprequestrecord_delete_contactrequestrecord", "ContactRequestRecord",
            {"email": "legacy@example.com", "group_label": "Legacy team"},
        ),
        (
            "default", "surveys", "0002_surveycreationreceipt_workplacesurveyrecord_and_more",
            "0003_retire_surveys", "WorkplaceSurveyRecord",
            {
                "public_id": "archived-poll", "name": "Legacy team", "deletion_key_hash": "hash",
                "created_at": datetime(2026, 11, 20, tzinfo=timezone.utc),
            },
        ),
    ],
)
def test_cutover_never_drops_historical_rows(alias, app, previous, current, model_name, values):
    connection = connections[alias]
    previous_targets = [(app, previous)]
    current_targets = [(app, current)]
    old_state = MigrationExecutor(connection).migrate(previous_targets)
    historical = old_state.apps.get_model(app, model_name).objects.using(alias)
    try:
        row = historical.create(**values)
        state = MigrationExecutor(connection).migrate(current_targets)
        assert historical.filter(pk=row.pk).exists()
        with pytest.raises(LookupError):
            state.apps.get_model(app, model_name)
    finally:
        historical.all().delete()
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())


def test_contact_migration_retains_old_link_and_creates_unlinked_requests():
    connection = connections["contacts"]
    old = MigrationExecutor(connection).migrate([
        ("contacts", "0004_helprequestrecord_delete_contactrequestrecord"),
    ])
    history = old.apps.get_model("contacts", "HelpRequestRecord").objects.using("contacts")
    values = {"email": "worker@example.com", "created_at": datetime.now(timezone.utc)}
    try:
        archived = history.create(id=uuid4(), survey_id="old", from_survey=True, **values)
        current = MigrationExecutor(connection).migrate([("contacts", "0005_independent_requests")])
        requests = current.apps.get_model("contacts", "HelpRequestRecord").objects.using("contacts")
        assert requests.get(pk=archived.pk).email == values["email"]
        assert history.get(pk=archived.pk).survey_id == "old"
        created = requests.create(id=uuid4(), **values)
        assert not hasattr(created, "survey_id")
        physical = history.get(pk=created.pk)
        assert physical.survey_id is None and physical.from_survey is None
    finally:
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
