"""Черга фонових задач (Redis + RQ)."""
from functools import lru_cache

from app.core.config import get_settings


@lru_cache
def get_queue():
    url = get_settings().redis_url
    if not url:
        return None
    from redis import Redis
    from rq import Queue

    return Queue("default", connection=Redis.from_url(url))


def enqueue(func_path: str, *args, **kwargs) -> bool:
    """Ставить задачу в чергу. Повертає False, якщо черга не налаштована."""
    q = get_queue()
    if q is None:
        return False
    q.enqueue(func_path, *args, retry=_retry(), **kwargs)
    return True


def _retry():
    from rq import Retry

    return Retry(max=3, interval=[10, 60, 300])
