"""Фонові задачі, які виконує worker."""
import logging

from app.core.clock import SystemClock
from app.core.db import SessionLocal
from app.core.events import DomainEvent
from app.infrastructure.email import get_email_sender

log = logging.getLogger("learnhub.tasks")


def handle_event_task(event_type: str, payload: dict) -> int:
    from app.modules.communication.handlers import handle_event

    with SessionLocal() as db:
        return handle_event(db, DomainEvent(event_type, payload))


def send_email_task(to: str, subject: str, body: str) -> None:
    get_email_sender().send(to, subject, body or subject)
    log.info("email sent to %s: %s", to, subject)


def deadline_reminders_task() -> int:
    from app.modules.communication.handlers import deadline_reminders

    with SessionLocal() as db:
        n = deadline_reminders(db, SystemClock().now())
    log.info("deadline reminders: %s", n)
    return n
