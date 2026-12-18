from collections.abc import Collection

from .entities import CLOSED_RETENTION, HelpRequest, HelpStatus, Situation
from .ports import Clock, HelpRepository


class RequestHelp:
    def __init__(self, requests: HelpRepository, clock: Clock):
        self.requests = requests
        self.clock = clock

    def execute(self, request_id: str, email: str, situations: Collection[Situation]) -> bool:
        email = email.strip()
        if not email or "@" not in email or len(email) > 254:
            raise ValueError("Saisis une adresse e-mail valide.")
        return self.requests.add_once(
            HelpRequest(request_id, email, frozenset(situations), self.clock.now())
        )


class MaintainHelpRequests:
    def __init__(self, requests: HelpRepository, clock: Clock):
        self.requests = requests
        self.clock = clock

    def transition(self, request_id: str, status: HelpStatus) -> None:
        self.requests.transition(request_id, status, self.clock.now())

    def purge(self) -> int:
        return self.requests.purge_closed(self.clock.now() - CLOSED_RETENTION)
