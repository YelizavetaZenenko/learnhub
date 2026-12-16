"""Фоновий обробник: виконує задачі з черги Redis і раз на 10 хв ставить нагадування про дедлайни."""
import logging
import threading
import time

from redis import Redis
from rq import Queue, Worker

from app.core.config import get_settings

logging.basicConfig(level=logging.INFO)
REMINDER_PERIOD_S = 600


def scheduler(queue: Queue, stop: threading.Event) -> None:
    while not stop.is_set():
        queue.enqueue("app.modules.communication.tasks.deadline_reminders_task")
        stop.wait(REMINDER_PERIOD_S)


def main() -> None:
    url = get_settings().redis_url
    if not url:
        raise SystemExit("REDIS_URL не задано")
    conn = Redis.from_url(url)
    for _ in range(30):  # чекаємо, поки Redis підніметься
        try:
            conn.ping()
            break
        except Exception:
            time.sleep(1)
    queue = Queue("default", connection=conn)
    stop = threading.Event()
    threading.Thread(target=scheduler, args=(queue, stop), daemon=True).start()
    try:
        Worker([queue], connection=conn).work(with_scheduler=True)
    finally:
        stop.set()


if __name__ == "__main__":
    main()
