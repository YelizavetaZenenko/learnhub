import logging
from dataclasses import dataclass, field
from typing import Protocol

from fastapi import Request

log = logging.getLogger("learnhub.events")


@dataclass
class DomainEvent:
    """Подія предметної області, на яку реагують сповіщення.

    type: material.published, assignment.created, submission.graded, enrolled, announcement.created
    """

    type: str
    payload: dict = field(default_factory=dict)


class NotificationPublisher(Protocol):
    def publish(self, event: DomainEvent) -> None: ...


class LoggingPublisher:
    """Реалізація за замовчуванням: поки модуль сповіщень не підключено, події лише пишуться в лог."""

    def publish(self, event: DomainEvent) -> None:
        log.info("event %s %s", event.type, event.payload)


class FakeNotificationPublisher:
    """Для тестів: запам'ятовує події."""

    def __init__(self) -> None:
        self.events: list[DomainEvent] = []

    def publish(self, event: DomainEvent) -> None:
        self.events.append(event)


def get_publisher(request: Request) -> NotificationPublisher:
    return getattr(request.app.state, "publisher", None) or LoggingPublisher()
