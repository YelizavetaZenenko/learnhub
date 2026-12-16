"""TC-10, TC-12 та комунікація (Ярослав)."""
from datetime import timedelta

from app.modules.communication.handlers import deadline_reminders
from tests.conftest import NOW


def test_grade_creates_notification(client, student, teacher, assignment):
    """TC-10: оцінка створює сповіщення студенту."""
    sub = client.post(f"/api/v1/assignments/{assignment.id}/submissions", json={"text": "звіт"},
                      headers={**student.auth, "Idempotency-Key": "n1"}).json()
    client.put(f"/api/v1/submissions/{sub['id']}/grade", json={"score": 8}, headers=teacher.auth)
    n = client.get("/api/v1/notifications", headers=student.auth).json()
    assert n["unread"] == 1
    assert n["items"][0]["type"] == "submission.graded"
    assert "8 з 10" in n["items"][0]["title"]
    client.post("/api/v1/notifications/read-all", headers=student.auth)
    assert client.get("/api/v1/notifications", headers=student.auth).json()["unread"] == 0


def test_deadline_reminder_job(db, student, make_user, make_course, assignment, client):
    """Задача нагадувань не надсилає повторно."""
    assert deadline_reminders(db, NOW) == 1
    assert deadline_reminders(db, NOW) == 0


def test_analytics_shows_inactive_students(client, db, teacher, course, make_user):
    """TC-12: аналітика показує неактивних студентів."""
    from app.modules.auth.models import User
    from app.modules.courses.models import Enrollment

    lazy = make_user("STUDENT", "Неактивний Студент")
    u = db.get(User, lazy.id)
    u.last_seen_at = NOW - timedelta(days=10)
    db.add(Enrollment(course_id=course.id, user_id=lazy.id, role="STUDENT"))
    db.commit()
    r = client.get(f"/api/v1/courses/{course.id}/analytics", headers=teacher.auth).json()
    names = [s["full_name"] for s in r["at_risk"]]
    assert "Неактивний Студент" in names and "Ігор Мельник" not in names
    sent = client.post(f"/api/v1/courses/{course.id}/analytics/remind",
                       json={"user_ids": [lazy.id], "message": "Зайдіть на курс"}, headers=teacher.auth)
    assert sent.json() == {"sent": 1}


def test_analytics_forbidden_for_student(client, student, course):
    assert client.get(f"/api/v1/courses/{course.id}/analytics", headers=student.auth).status_code == 403


def test_announcement_notifies_students(client, teacher, student, course):
    r = client.post(f"/api/v1/courses/{course.id}/announcements",
                    json={"title": "Консультація", "body": "У четвер о 15:00"}, headers=teacher.auth)
    assert r.status_code == 201
    assert client.get(f"/api/v1/courses/{course.id}/announcements", headers=student.auth).json()[0]["title"] \
        == "Консультація"
    items = client.get("/api/v1/notifications", headers=student.auth).json()["items"]
    assert items[0]["type"] == "announcement.created"


def test_comments(client, teacher, student, assignment):
    url = f"/api/v1/assignments/{assignment.id}/comments"
    client.post(url, json={"body": "Можна здати у docx?"}, headers=student.auth)
    client.post(url, json={"body": "Лише PDF"}, headers=teacher.auth)
    assert [c["author_role"] for c in client.get(url, headers=student.auth).json()] == ["STUDENT", "TEACHER"]


def test_calendar(client, student, assignment):
    items = client.get("/api/v1/calendar", headers=student.auth).json()
    assert items[0]["title"] == "Лабораторна робота 1" and items[0]["done"] is False


def test_notification_settings(client, student):
    r = client.put("/api/v1/notifications/settings", json={"email_types": ["submission.graded"]},
                   headers=student.auth)
    assert r.json()["email_types"] == ["submission.graded"]
    assert client.put("/api/v1/notifications/settings", json={"email_types": ["x"]},
                      headers=student.auth).status_code == 422


def test_audit_log(client, admin, student):
    client.post("/api/v1/auth/login", json={"email": student.email, "password": "bad-password"})
    client.post("/api/v1/groups", json={"name": "ПЗ-99"}, headers=admin.auth)
    log = client.get("/api/v1/audit", headers=admin.auth).json()
    actions = {(e["action"], e["status"]) for e in log}
    assert ("POST /api/v1/auth/login", 401) in actions
    assert ("POST /api/v1/groups", 201) in actions
    assert client.get("/api/v1/audit", headers=student.auth).status_code == 403
