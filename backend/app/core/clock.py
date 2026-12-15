from datetime import UTC, datetime
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime: ...


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class FixedClock:
    """Годинник для тестів: час задається вручну."""

    def __init__(self, at: datetime):
        self.at = at

    def now(self) -> datetime:
        return self.at

    def advance(self, **delta) -> None:
        from datetime import timedelta

        self.at = self.at + timedelta(**delta)


_clock: Clock = SystemClock()


def get_clock() -> Clock:
    return _clock


def as_utc(dt: datetime) -> datetime:
    """SQLite повертає дати без часового поясу; приводимо все до UTC."""
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
