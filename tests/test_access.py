import base64
import sys
from io import StringIO

import pytest
from django.core.management import call_command, CommandError
from django.urls import reverse
from django_otp.oath import totp
from django_otp.plugins.otp_totp.models import TOTPDevice

pytestmark = pytest.mark.django_db


def test_admin_enforces_otp_and_never_redisplays_password(client, admin_user):
    login = reverse("admin:login")
    assert b'name="otp_token"' in client.get(login).content
    password = "test-password-never-reflected"
    admin_user.set_password(password)
    admin_user.save()
    credentials = {"username": admin_user.username, "password": password}
    failed = client.post(login, {**credentials, "otp_token": "123456"})
    assert failed.status_code == 200 and password.encode() not in failed.content
    device = TOTPDevice.objects.create(user=admin_user, confirmed=True)
    assert client.post(login, credentials).status_code == 200
    token = str(totp(device.bin_key)).zfill(6)
    assert client.post(login, {**credentials, "otp_token": token}).status_code == 302
    assert client.get(reverse("admin:index")).status_code == 200
    device.confirmed = False
    device.save()
    assert client.get(reverse("admin:index")).status_code == 302


def test_enroll_totp_is_interactive_and_transactional(admin_user, monkeypatch):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    with pytest.raises(CommandError, match="console"):
        call_command("enroll_totp", admin_user.username)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    with pytest.raises(CommandError, match="introuvable"):
        call_command("enroll_totp", "nobody")
    old = TOTPDevice.objects.create(user=admin_user, confirmed=True)
    monkeypatch.setattr("getpass.getpass", lambda prompt: "incorrect")
    with pytest.raises(CommandError, match="Code incorrect"):
        call_command("enroll_totp", admin_user.username, stdout=StringIO())
    assert TOTPDevice.objects.get(confirmed=True) == old
    output = StringIO()

    def confirm(prompt):
        key = base64.b32decode(output.getvalue().split()[-1])
        return str(totp(key)).zfill(6)

    monkeypatch.setattr("getpass.getpass", confirm)
    call_command("enroll_totp", admin_user.username, stdout=output)
    assert TOTPDevice.objects.get() != old
