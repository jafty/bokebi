from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from domain.entities import HelpRequest, HelpStatus, Situation
from domain.use_cases import MaintainHelpRequests, RequestHelp

NOW = datetime(2026, 11, 20, tzinfo=timezone.utc)


class FixedClock:
    def now(self):
        return NOW


class MemoryHelpRequests:
    def __init__(self):
        self.requests = {}

    def add_once(self, request):
        if request.id in self.requests:
            return False
        self.requests[request.id] = request
        return True

    def transition(self, request_id, status, now):
        self.requests[request_id] = self.requests[request_id].transition(status, now)

    def purge_closed(self, cutoff):
        eligible = [
            request.id for request in self.requests.values()
            if request.closed_at is not None and request.closed_at <= cutoff
        ]
        for request_id in eligible:
            del self.requests[request_id]
        return len(eligible)


@pytest.fixture
def request_record():
    return HelpRequest("request-id", "person@example.com", frozenset({Situation.WAGES}), NOW)


def test_help_request_allows_no_situations_and_is_replayed():
    requests = MemoryHelpRequests()
    submit = RequestHelp(requests, FixedClock())
    assert submit.execute("one", " person@example.com ", ())
    assert not submit.execute("one", "second@example.com", ())
    assert requests.requests["one"].email == "person@example.com"
    assert not requests.requests["one"].situations
    assert requests.requests["one"].created_at == NOW


LONG_EMAIL = "a" * 64 + "@" + ("b" * 62 + ".") * 2 + "c" * 59


def test_request_accepts_254_characters():
    email = LONG_EMAIL + ".org"
    assert len(email) == 254
    assert RequestHelp(MemoryHelpRequests(), FixedClock()).execute("one", email, ())


@pytest.mark.parametrize("email", [" ", "invalid", LONG_EMAIL + ".info"])
def test_help_request_validates_email(email):
    with pytest.raises(ValueError, match=r"^Saisis une adresse e-mail valide\.$"):
        RequestHelp(MemoryHelpRequests(), FixedClock()).execute("one", email, ())


def test_help_request_review_date_and_transitions(request_record):
    assert request_record.review_at == NOW + timedelta(days=7)
    with pytest.raises(ValueError):
        request_record.transition(HelpStatus.IN_PROGRESS, NOW)
    contacted = request_record.transition(HelpStatus.CONTACTED, NOW)
    assert contacted.transition(HelpStatus.CONTACTED, NOW + timedelta(hours=1)) is contacted
    active = contacted.transition(HelpStatus.IN_PROGRESS, NOW)
    closed = active.transition(HelpStatus.CLOSED, NOW + timedelta(hours=24))
    assert closed.contacted_at == NOW
    assert closed.closed_at == NOW + timedelta(hours=24)
    with pytest.raises(ValueError):
        closed.transition(HelpStatus.NEW, NOW)


def test_retention_includes_cutoff_and_only_closed(request_record):
    repo = MemoryHelpRequests()
    repo.add_once(request_record)
    closed_at = NOW - timedelta(days=30)
    repo.add_once(replace(request_record, id="expired").transition(HelpStatus.CLOSED, closed_at))
    repo.add_once(replace(request_record, id="just-closed").transition(HelpStatus.CLOSED, closed_at + timedelta(seconds=1)))
    use_case = MaintainHelpRequests(repo, FixedClock())
    assert use_case.purge() == 1
    use_case.transition(request_record.id, HelpStatus.CONTACTED)
    assert repo.requests[request_record.id].contacted_at == NOW
    assert "just-closed" in repo.requests


def test_situation_codes_must_be_known(request_record):
    with pytest.raises(ValueError, match="Situation inconnue"):
        replace(request_record, situations=frozenset({"unknown"}))
