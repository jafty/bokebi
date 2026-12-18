from datetime import timedelta
from uuid import uuid4

import pytest
from django.core import mail
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from contacts.models import HelpRequestRecord
from contacts.notifications import send_help_notification
from domain.entities import HelpStatus, Situation
from django.contrib.sessions.models import Session
from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.plugins.otp_totp.models import TOTPDevice
from test_views import ask, token

pytestmark = pytest.mark.django_db(databases=["default", "contacts"])
QUEUE = "admin:contacts_helprequestrecord_changelist"


def test_alert_after_commit_is_generic_and_sent_once(client, settings, django_capture_on_commit_callbacks):
    settings.CONTACT_NOTIFICATION_RECIPIENTS = ["operator@example.com"]
    settings.BOKEBI_PUBLIC_URL = "https://bokebi.example"
    form_token = token(client, "/aide/")
    data = {"email": "submitter@example.com", "flow": form_token, "situations": [Situation.PRESSURE]}
    with django_capture_on_commit_callbacks(using="contacts", execute=True):
        assert client.post("/aide/", data).status_code == 302
        assert client.post("/aide/", data).status_code == 302
    assert len(mail.outbox) == 1
    [alert] = mail.outbox
    assert alert.to == ["operator@example.com"]
    assert f"https://bokebi.example{reverse(QUEUE)}" in alert.body
    record = HelpRequestRecord.objects.get()
    assert all(value not in alert.subject + alert.body for value in (record.email, str(record.id), str(Situation.PRESSURE)))
    assert record.notification_due_at is None


def test_timeout_keeps_request_and_retries_only_when_due(
    client, settings, monkeypatch, django_capture_on_commit_callbacks, caplog,
):
    settings.CONTACT_NOTIFICATION_RECIPIENTS = ["operator@example.com"]

    def timeout(*args, **kwargs):
        raise TimeoutError("private diagnostic text")

    with monkeypatch.context() as patch:
        patch.setattr("contacts.notifications.send_mail", timeout)
        with django_capture_on_commit_callbacks(using="contacts", execute=True):
            assert ask(client).status_code == 302
    row = HelpRequestRecord.objects.get()
    assert row.notification_due_at > row.created_at
    assert "TimeoutError" in caplog.text
    assert "private diagnostic text" not in caplog.text
    send_help_notification(row.pk, row.created_at)
    assert not mail.outbox
    HelpRequestRecord.objects.update(notification_due_at=timezone.now())
    call_command("maintain_bokebi")
    assert len(mail.outbox) == 1
    row.refresh_from_db()
    assert row.notification_due_at is None


@pytest.mark.parametrize("recipients", [[], ["operator@example.com"]])
def test_unconfigured_or_unsent_alert_remains_due(client, settings, monkeypatch, recipients):
    settings.CONTACT_NOTIFICATION_RECIPIENTS = recipients
    monkeypatch.setattr("contacts.notifications.send_mail", lambda *args: 0)
    ask(client)
    row = HelpRequestRecord.objects.get()
    send_help_notification(row.pk, timezone.now())
    row.refresh_from_db()
    assert row.notification_due_at > timezone.now()


def test_deferred_alert_only_sends_during_maintenance(client, settings, django_capture_on_commit_callbacks):
    settings.CONTACT_NOTIFICATION_RECIPIENTS = ["operator@example.com"]
    settings.BOKEBI_DEFER_NOTIFICATIONS = True
    with django_capture_on_commit_callbacks(using="contacts", execute=True):
        ask(client)
    assert not mail.outbox
    call_command("maintain_bokebi")
    call_command("maintain_bokebi")
    assert len(mail.outbox) == 1


def test_maintenance_purges_only_expired_sessions_and_closed_dossiers(client):
    ask(client)
    now = timezone.now()
    cutoff = now - timedelta(days=30)
    Session.objects.create(session_key="expired", expire_date=cutoff, session_data="")
    HelpRequestRecord.objects.update(status=HelpStatus.CLOSED, closed_at=cutoff)
    recently_closed = HelpRequestRecord.objects.create(
        id=uuid4(), email="closed@example.com", created_at=cutoff,
        status=HelpStatus.CLOSED, closed_at=cutoff + timedelta(minutes=5),
    )
    pending = HelpRequestRecord.objects.create(
        id=uuid4(), email="pending@example.com", created_at=cutoff,
    )
    call_command("maintain_bokebi")
    assert set(HelpRequestRecord.objects.values_list("pk", flat=True)) == {recently_closed.pk, pending.pk}
    assert Session.objects.get().session_key == client.session.session_key


def verify_device(client, user):
    device = TOTPDevice.objects.create(user=user, confirmed=True)
    session = client.session
    session[DEVICE_ID_SESSION_KEY] = device.persistent_id
    session.save()


@pytest.fixture
def verified_client(admin_client, admin_user):
    verify_device(admin_client, admin_user)
    return admin_client


def test_admin_is_private_and_requires_permission(client, verified_client, django_user_model):
    ask(client, situations=[Situation.OVERTIME])
    row = HelpRequestRecord.objects.get()
    HelpRequestRecord.objects.update(created_at=timezone.now() - timedelta(days=7))
    ask(client, email="colleague@example.com")
    queue = reverse(QUEUE)
    assert client.get(queue).status_code == 302
    user = django_user_model.objects.create_user(username="staff", is_staff=True)
    client.force_login(user)
    assert client.get(queue).status_code == 302
    verify_device(client, user)
    assert client.get(queue).status_code == 403
    listing = verified_client.get(queue)
    assert "no-store" in listing["Cache-Control"]
    assert b"colleague@example.com" in listing.content
    assert "À revoir" in listing.content.decode() and b"sondage" not in listing.content
    detail = reverse("admin:contacts_helprequestrecord_change", args=[row.pk])
    assert "ni payées ni récupérées" in verified_client.get(detail).content.decode()
    assert verified_client.post(detail, {"email": "changed@example.com"}).status_code == 403
    HelpRequestRecord.objects.filter(pk=row.pk).update(situations=["pay", "unknown"])
    assert "Évolution du poste" in verified_client.get(detail).content.decode()
    assert verified_client.get(reverse("admin:contacts_helprequestrecord_add")).status_code == 403
    assert verified_client.get(reverse("admin:contacts_helprequestrecord_delete", args=[row.pk])).status_code == 403


def test_admin_status_actions_enforce_domain_rules_and_stop_notifications(client, verified_client):
    ask(client)
    queue = reverse(QUEUE)
    record = HelpRequestRecord.objects.get()
    selection = {"_selected_action": [str(record.pk)]}
    invalid = verified_client.post(queue, {"action": "mark_in_progress", **selection}, follow=True)
    assert b"sans changement de statut" in invalid.content
    for action, status in (
        ("mark_contacted", HelpStatus.CONTACTED),
        ("mark_in_progress", HelpStatus.IN_PROGRESS),
        ("mark_closed", HelpStatus.CLOSED),
    ):
        assert verified_client.post(queue, {"action": action, **selection}).status_code == 302
        record.refresh_from_db()
        assert record.status == status
    assert record.notification_due_at is None
    assert record.created_at <= record.contacted_at <= record.closed_at


    assert "À revoir" not in verified_client.get(queue).content.decode()


def test_idempotent_new_status_keeps_pending_notification(client):
    from contacts.repositories import DjangoHelpRepository

    ask(client)
    row = HelpRequestRecord.objects.get()
    due = row.notification_due_at
    DjangoHelpRepository().transition(row.pk, HelpStatus.NEW, timezone.now())
    row.refresh_from_db()
    assert row.notification_due_at == due


def test_brevo_http_failure_logs_status_without_response_body(client, settings, monkeypatch, caplog):
    from io import BytesIO
    from urllib.error import HTTPError

    settings.CONTACT_NOTIFICATION_RECIPIENTS = ["operator@example.com"]

    def fail(*args):
        raise HTTPError("https://api.brevo.com", 401, "unauthorized", {}, BytesIO(b"private data"))

    monkeypatch.setattr("contacts.notifications.send_mail", fail)
    ask(client)
    row = HelpRequestRecord.objects.get()
    send_help_notification(row.pk, timezone.now())
    row.refresh_from_db()
    assert "Brevo HTTP 401" in caplog.text
    assert "private data" not in caplog.text
    assert row.notification_due_at is not None
