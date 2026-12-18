import logging
import re
import time

import pytest
from django.test import Client

from config.privacy import SafeRequestFormatter
from contacts.models import HelpRequestRecord
from domain.entities import Situation
from surveys.session import FLOW_LIFETIME

pytestmark = pytest.mark.django_db(databases=["default", "contacts"])
EMAIL = "private@example.com"
SIGNAL = "https://signal.me/#eu/" + "aZ-_" * 16


def token(client, route):
    response = client.get(route)
    return re.search(rb'name="flow" value="([^"]+)"', response.content)[1].decode()


def ask(client, route="/aide/", email=EMAIL, **fields):
    return client.post(route, {"email": email, "flow": token(client, route), **fields})


def test_landing_has_one_action_in_hero_and_explains_small_team_support(client):
    response = client.get("/")
    html = response.content.decode()
    hero = html.split('<section class="hero">')[1].split('</section>')[0]
    assert hero.count("<a ") == 1
    assert 'href="/aide/">Recevoir de l’aide' in hero
    assert "Gratuit et confidentiel" in hero
    assert "<svg" not in html and "On peut faire le point" not in html
    assert "Toulouse et sa métropole" not in hero and "seulement trois" in html
    assert "<details" not in html and "On ne contacte pas ton employeur" in html
    assert "une association, un collectif, un syndicat ou un organisme" in html.lower()
    assert "sans ton accord" in html and "plusieurs jours" in html
    assert "développeur" not in html and "signal.me" not in html
    assert "default-src 'self'" in response["Content-Security-Policy"]
    assert not response.cookies


@pytest.mark.parametrize("page", ["legal", "privacy", "ethics", "contact"])
def test_information_pages(client, page, settings):
    settings.BOKEBI_CONTROLLER = "Entité <test>"
    settings.BOKEBI_HOSTING_INFO = "Coordonnées de l’hébergeur"
    settings.BOKEBI_RETENTION_INFO = "Durées confirmées"
    response = client.get(f"/informations/{page}/")
    assert response.status_code == 200
    if page in ("legal", "privacy"):
        assert "Entité &lt;test&gt;" in response.content.decode()
        assert "Coordonnées de l’hébergeur" in response.content.decode()
    assert ("Durées confirmées" in response.content.decode()) == (page == "privacy")
    assert client.get("/informations/unlisted/").status_code == 404


def test_optional_signal_never_replaces_form(client, settings):
    settings.BOKEBI_SIGNAL_URL = SIGNAL
    html = client.get("/").content.decode()
    assert f'href="{SIGNAL}" rel="noreferrer noopener"' in html
    assert "Écrire sur Signal" in html and 'href="/aide/"' in html
    assert "<svg" not in html
    contact = client.get("/informations/contact/").content.decode()
    assert "Le formulaire fonctionne sans Signal" in contact and "numéro" in contact


@pytest.mark.parametrize("url", [
    "https://signal.me/#p/+33000000000", "https://signal.group/#anything",
    SIGNAL + "?source=a", SIGNAL[:-1], SIGNAL.replace("signal.me", "example.com"), "javascript:alert(1)",
])
def test_invalid_signal_link_stays_hidden(client, settings, url):
    settings.BOKEBI_SIGNAL_URL = url
    assert "Écrire sur Signal" not in client.get("/").content.decode()
    assert url not in client.get("/informations/contact/").content.decode()


def test_pause_blocks_already_open_forms_and_hides_signal(client, settings):
    flow = token(client, "/aide/")
    settings.BOKEBI_SIGNAL_URL = SIGNAL
    settings.BOKEBI_PAUSED = True
    for url in ("/", "/informations/contact/", "/faire-le-point/"):
        html = client.get(url).content.decode()
        assert "signal.me" not in html and 'href="/aide/"' not in html
    assert client.get("/aide/").status_code == 503
    assert client.post("/aide/", {"email": EMAIL, "flow": flow}).status_code == 503
    assert not HelpRequestRecord.objects.exists()


def test_share_and_checklist_collect_nothing(client, settings):
    settings.BOKEBI_PUBLIC_URL = "https://bokebi.example"
    share = client.get("/partager/?source=private")
    assert not share.cookies and b"private" not in share.content
    assert share.content.count(b"<textarea readonly") == 3
    assert b'data-share-url="https://bokebi.example/"' in share.content
    assert b"https://www.bokebi.fr/" not in share.content
    assert b">https://bokebi.example/" not in share.content
    assert b'bokebi-qr.svg' in share.content
    checklist = client.get("/faire-le-point/")
    assert checklist.content.count(b"<li>") == 6 and not checklist.cookies
    for page in [share, checklist]:
        assert b"<form" not in page.content
        assert client.post(page.request["PATH_INFO"]).status_code == 405


def test_retired_urls_reveal_nothing_and_never_accept_contacts(client, django_assert_num_queries):
    for url in ("/surveys/new/", "/s/abc/", "/s/xyz/results/", "/s/xyz/delete/",
                "/s/xyz/aide/", "/aide/abc/partage/", "/aide/xyz/lien/"):
        with django_assert_num_queries(0), django_assert_num_queries(0, using="contacts"):
            response = client.get(url)
            post = client.post(url, {"email": EMAIL})
        assert response.status_code == post.status_code == 410
        assert response.content == post.content == client.get("/s/old/").content
        assert response["Referrer-Policy"] == "no-referrer"
        assert "no-store" in response["Cache-Control"]
        assert not response.cookies


def test_form_is_minimal_and_csrf_protected():
    client = Client(enforce_csrf_checks=True)
    response = client.get("/aide/")
    html = response.content.decode()
    assert set(re.findall(r'<input [^>]*name="([^"]+)"', html)) == {
        "csrfmiddlewaretoken", "flow", "situations", "email",
    }
    assert html.count('type="checkbox"') == len(Situation) == 10
    assert html.count("<legend>") == 4 and html.count(" required") == 1
    assert "no-store" in response["Cache-Control"]
    assert "noindex" in response["X-Robots-Tag"]
    refused = ask(client)
    assert refused.status_code == 403
    assert b"Revenir au formulaire" in refused.content
    assert not HelpRequestRecord.objects.exists()


def test_email_only_and_session_bound_confirmation(client):
    response = ask(client)
    assert response.status_code == 302
    row = HelpRequestRecord.objects.get()
    assert not row.situations and row.email == EMAIL
    assert not any(value in response.url for value in (EMAIL, str(row.pk), row.pk.hex))
    assert client.get(response.url + "bad/").status_code == 404
    assert Client().get(response.url).status_code == 404
    receipt = client.get(response.url)
    assert receipt.status_code == 200
    assert receipt["Referrer-Policy"] == "no-referrer"
    assert EMAIL.encode() not in receipt.content
    assert b'href="/partager/"' in receipt.content
    assert client.get("/partager/").content == Client().get("/partager/").content


def test_replay_preserves_first_submission_and_separate_tabs_work(client):
    flows = [token(client, "/aide/") for _ in range(2)]
    choices = ["schedule", "contract", "schedule"]
    data = {"flow": flows[0], "email": EMAIL, "situations": choices, "survey_id": "ignore"}
    assert client.post("/aide/", data).status_code == 302
    assert client.post("/aide/", {**data, "email": "other@example.com"}).status_code == 302
    row = HelpRequestRecord.objects.get()
    assert row.situations == ["contract", "schedule"] and row.email == EMAIL
    assert client.post("/aide/", {**data, "flow": flows[1]}).status_code == 302
    assert HelpRequestRecord.objects.count() == 2


@pytest.mark.parametrize("email, choices", [
    ("not-an-email", ["wages"]), ("", []), (EMAIL, ["health"]), (EMAIL, ["unknown"]),
])
def test_invalid_request_is_not_saved(client, email, choices):
    response = ask(client, email=email, situations=choices)
    assert response.status_code == 400
    assert b'role="alert"' in response.content
    assert not HelpRequestRecord.objects.exists()


def test_expired_and_foreign_tokens_must_be_resubmitted(client, monkeypatch):
    foreign = token(Client(), "/aide/")
    flow = token(client, "/aide/")
    receipt = ask(client).url
    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now + FLOW_LIFETIME + 1)
    assert client.get(receipt).status_code == 404
    for invalid in ("", foreign, flow):
        response = client.post("/aide/", {"flow": invalid, "email": EMAIL, "situations": ["other"]})
        assert response.status_code == 400
        assert "expiré" in response.content.decode() and b"checked" in response.content
        assert response.context["flow"] != invalid
    assert HelpRequestRecord.objects.count() == 1
    assert client.post("/aide/", {"flow": response.context["flow"], "email": EMAIL}).status_code == 302


def test_log_formatter_drops_sensitive_details():
    record = logging.LogRecord("django.request", logging.ERROR, "", 1, "/aide/secret/ %s", (EMAIL,), None)
    record.status_code = 400
    assert SafeRequestFormatter().format(record) == "ERROR django.request HTTP 400"
