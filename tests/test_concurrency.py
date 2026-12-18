from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from django.db import connections

from contacts.clock import SystemClock
from contacts.models import HelpRequestRecord
from contacts.repositories import DjangoHelpRepository
from domain.entities import Situation
from domain.use_cases import RequestHelp


@pytest.mark.django_db(transaction=True, databases=["default", "contacts"])
def test_concurrent_submissions_preserve_one_record_per_form(settings):
    if connections["contacts"].vendor != "postgresql":
        pytest.skip("Exige PostgreSQL pour vérifier les transactions concurrentes.")
    settings.BOKEBI_DEFER_NOTIFICATIONS = True
    barrier = Barrier(4)
    submit = RequestHelp(DjangoHelpRepository(), SystemClock())

    def send(request_id):
        try:
            barrier.wait(timeout=10)
            return submit.execute(request_id, "person@example.com", [Situation.SCHEDULE])
        finally:
            connections.close_all()

    shared = uuid4().hex
    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(send, [shared, shared, uuid4().hex, uuid4().hex]))
    assert sum(outcomes) == 3
    assert HelpRequestRecord.objects.filter(notification_due_at__isnull=False).count() == 3
