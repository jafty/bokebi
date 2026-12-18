from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import StrEnum

FIRST_REVIEW = timedelta(days=7)
CLOSED_RETENTION = timedelta(days=30)


class Situation(StrEnum):
    WAGES = "wages"
    OVERTIME = "overtime"
    SCHEDULE = "schedule"
    BREAKS = "breaks"
    WORKLOAD = "workload"
    PRESSURE = "pressure"
    DIFFICULT_TASKS = "difficult_tasks"
    RESPONSIBILITIES = "responsibilities"
    CONTRACT = "contract"
    OTHER = "other"


class HelpStatus(StrEnum):
    NEW = "new"
    CONTACTED = "contacted"
    IN_PROGRESS = "in_progress"
    CLOSED = "closed"


NEXT_STATUSES = {
    HelpStatus.NEW: (HelpStatus.CONTACTED, HelpStatus.CLOSED),
    HelpStatus.CONTACTED: (HelpStatus.IN_PROGRESS, HelpStatus.CLOSED),
    HelpStatus.IN_PROGRESS: (HelpStatus.CLOSED,),
    HelpStatus.CLOSED: (),
}


@dataclass(frozen=True)
class HelpRequest:
    id: str
    email: str
    situations: frozenset[Situation]
    created_at: datetime
    status: HelpStatus = HelpStatus.NEW
    contacted_at: datetime | None = None
    closed_at: datetime | None = None

    def __post_init__(self):
        if not self.situations.issubset(Situation):
            raise ValueError("Situation inconnue.")

    @property
    def review_at(self) -> datetime:
        return self.created_at + FIRST_REVIEW

    def transition(self, status: HelpStatus, now: datetime) -> "HelpRequest":
        if status == self.status:
            return self
        if status not in NEXT_STATUSES[self.status]:
            raise ValueError("Transition de statut impossible.")
        return replace(
            self,
            status=status,
            contacted_at=now if status == HelpStatus.CONTACTED else self.contacted_at,
            closed_at=now if status == HelpStatus.CLOSED else None,
        )
