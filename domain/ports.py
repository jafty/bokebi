from datetime import datetime
from typing import Protocol

from .entities import HelpRequest, HelpStatus


class HelpRepository(Protocol):
    def add_once(self, request: HelpRequest) -> bool: ...
    def transition(self, request_id: str, status: HelpStatus, now: datetime) -> None: ...
    def purge_closed(self, cutoff: datetime) -> int: ...


class Clock(Protocol):
    def now(self) -> datetime: ...
