"""Реакція на події інших модулів: створення сповіщень і листів."""
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.events import DomainEvent
from app.infrastructure.queue import enqueue
from app.modules.assessments.interfaces import AssessmentReader
from app.modules.auth.interfaces import User
from app.modules.communication.models import Notification, NotificationPrefs
from app.modules.communication.schemas import DEFAULT_EMAIL_TYPES
from app.modules.courses.interfaces import SqlCourseAccess


def notify(db: Session, user_ids: list[int], type_: str, title: str, body: str = "", link: str | None = None,
           send_email: bool = True) -> int:
    for uid in user_ids:
        db.add(Notification(user_id=uid, type=type_, title=title, body=body, link=link))
    db.commit()
    if send_email:
        for uid in user_ids:
            prefs = db.get(NotificationPrefs, uid)
            types = prefs.email_types if prefs else DEFAULT_EMAIL_TYPES
            user = db.get(User, uid)
            if user and type_ in types:
                if not enqueue("app.modules.communication.tasks.send_email_task", user.email, title, body):
                    from app.modules.communication.tasks import send_email_task

                    send_email_task(user.email, title, body)
    return len(user_ids)


def handle_event(db: Session, event: DomainEvent) -> int:
    p = event.payload
    access = SqlCourseAccess(db)
    if event.type == "enrolled":
        return notify(db, p["user_ids"], event.type, f"Вас зараховано на курс «{p['course_title']}»",
                      link=f"/courses/{p['course_id']}", send_email=False)
    if event.type == "material.published":
        if p.get("visible_from"):
            return 0  # відкладений матеріал: сповіщення не надсилаємо
        return notify(db, access.student_ids(p["course_id"]), event.type, f"Новий матеріал: {p['title']}",
                      f"Курс «{p['course_title']}»", f"/courses/{p['course_id']}")
    if event.type == "assignment.created":
        due = datetime.fromisoformat(p["due_at"]).strftime("%d.%m.%Y %H:%M")
        return notify(db, access.student_ids(p["course_id"]), event.type, f"Нове завдання: {p['title']}",
                      f"Курс «{p['course_title']}», дедлайн {due} (UTC)", f"/assignments/{p['assignment_id']}")
    if event.type == "submission.graded":
        return notify(db, [p["student_id"]], event.type, f"Оцінка за «{p['title']}»: {p['score']} з {p['max_score']}",
                      "", f"/assignments/{p['assignment_id']}")
    if event.type == "announcement.created":
        return notify(db, access.student_ids(p["course_id"]), event.type, f"Оголошення: {p['title']}",
                      p.get("body", "")[:500], f"/courses/{p['course_id']}")
    return 0


def who_to_remind(student_ids: list[int], submitted: set[int], already: set[int]) -> list[int]:
    """Нагадування отримують лише ті, хто не здав і ще не отримав нагадування."""
    return [s for s in student_ids if s not in submitted and s not in already]


def deadline_reminders(db: Session, now: datetime) -> int:
    reader = AssessmentReader(db)
    access = SqlCourseAccess(db)
    sent = 0
    for a in reader.due_between(now, now + timedelta(hours=24)):
        link = f"/assignments/{a.id}"
        already = set(db.scalars(select(Notification.user_id).where(
            Notification.type == "deadline.reminder", Notification.link == link)))
        targets = who_to_remind(access.student_ids(a.course_id), reader.submitted_student_ids(a.id), already)
        if targets:
            sent += notify(db, targets, "deadline.reminder", f"До дедлайну «{a.title}» менше доби",
                           "Ви ще не здали роботу.", link)
    return sent
