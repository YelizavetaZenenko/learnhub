import logging

from app.core.events import DomainEvent
from app.infrastructure.queue import enqueue

log = logging.getLogger("learnhub.events")


class RqNotificationPublisher:
    """Ставить подію в чергу Redis; worker створює сповіщення і листи.
    Якщо черга не налаштована (локальна розробка), подія обробляється одразу."""

    def publish(self, event: DomainEvent) -> None:
        try:
            if enqueue("app.modules.communication.tasks.handle_event_task", event.type, event.payload):
                return
        except Exception:  # Redis недоступний: сповіщення не мають ламати основну операцію
            log.exception("queue unavailable, handling event inline")
        SyncNotificationPublisher().publish(event)


class SyncNotificationPublisher:
    def publish(self, event: DomainEvent) -> None:
        from app.modules.communication.tasks import handle_event_task

        try:
            handle_event_task(event.type, event.payload)
        except Exception:
            log.exception("event %s failed", event.type)
