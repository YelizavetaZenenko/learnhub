from datetime import UTC, datetime, timedelta

from app.modules.communication.models import Announcement, Notification


def seed(db, ctx: dict) -> None:
    now = datetime.now(UTC)
    course, teacher, students = ctx["course"], ctx["teacher"], ctx["students"]
    db.add(Announcement(course_id=course.id, author_id=teacher.id, title="Консультація перед ЛР1",
                        body="У четвер о 15:00 проведу онлайн-консультацію щодо діаграм C4."))
    # частина студентів давно не заходила — це видно в аналітиці
    for i, s in enumerate(students):
        s.last_seen_at = now - timedelta(days=[0, 1, 2, 0, 3, 1, 9, 12, 0, 15][i])
    db.add(Notification(user_id=students[0].id, type="announcement.created",
                        title="Оголошення: Консультація перед ЛР1",
                        body="У четвер о 15:00 проведу онлайн-консультацію щодо діаграм C4.",
                        link=f"/courses/{course.id}"))
