"""TC-06 та здача/оцінювання робіт (Михайло)."""
from datetime import timedelta


def test_repeated_submit_no_duplicate(client, student, assignment):
    headers = {**student.auth, "Idempotency-Key": "k-81"}
    body = {"file_key": "subs/42/report.pdf"}
    url = f"/api/v1/assignments/{assignment.id}/submissions"

    first = client.post(url, json=body, headers=headers)
    second = client.post(url, json=body, headers=headers)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]


def test_resubmit_creates_new_attempt(client, student, assignment):
    url = f"/api/v1/assignments/{assignment.id}/submissions"
    client.post(url, json={"text": "v1"}, headers={**student.auth, "Idempotency-Key": "a"})
    r = client.post(url, json={"text": "v2"}, headers={**student.auth, "Idempotency-Key": "b"})
    assert r.json()["attempt_no"] == 2
    history = client.get(url, headers=student.auth).json()
    assert [s["attempt_no"] for s in history] == [2, 1]


def test_late_submission_marked(client, student, assignment, clock):
    clock.advance(days=6)
    r = client.post(f"/api/v1/assignments/{assignment.id}/submissions", json={"text": "пізно"},
                    headers={**student.auth, "Idempotency-Key": "late"})
    assert r.json()["is_late"] is True
    assert r.json()["status"] == "LATE"


def test_empty_submission_rejected(client, student, assignment):
    r = client.post(f"/api/v1/assignments/{assignment.id}/submissions", json={},
                    headers={**student.auth, "Idempotency-Key": "x"})
    assert r.status_code == 422


def test_upload_url_and_teacher_sees_submission(client, student, teacher, assignment):
    up = client.post(f"/api/v1/assignments/{assignment.id}/upload-url",
                     json={"file_name": "звіт.pdf", "size": 2048}, headers=student.auth).json()
    assert up["file_key"].startswith(f"subs/{assignment.id}/{student.id}/")
    client.post(f"/api/v1/assignments/{assignment.id}/submissions",
                json={"file_key": up["file_key"], "file_name": "звіт.pdf"},
                headers={**student.auth, "Idempotency-Key": "u1"})
    subs = client.get(f"/api/v1/assignments/{assignment.id}/submissions", headers=teacher.auth).json()
    assert subs[0]["student_name"] == "Ігор Мельник"
    d = client.get(f"/api/v1/submissions/{subs[0]['id']}/download", headers=teacher.auth)
    assert d.status_code == 200


def test_grade_and_score_validation(client, student, teacher, assignment):
    sub = client.post(f"/api/v1/assignments/{assignment.id}/submissions", json={"text": "звіт"},
                      headers={**student.auth, "Idempotency-Key": "g"}).json()
    url = f"/api/v1/submissions/{sub['id']}/grade"
    assert client.put(url, json={"score": 11}, headers=teacher.auth).status_code == 422
    r = client.put(url, json={"score": 9, "feedback": "Добре"}, headers=teacher.auth)
    assert r.json()["grade"]["score"] == 9
    assert client.put(url, json={"score": 9}, headers=student.auth).status_code == 403
    a = client.get(f"/api/v1/assignments/{assignment.id}", headers=student.auth).json()
    assert a["my_status"] == "GRADED" and a["my_score"] == 9


def test_teacher_creates_assignment(client, teacher, course, clock):
    url = f"/api/v1/courses/{course.id}/assignments"
    past = {"title": "ЛР0", "due_at": (clock.now() - timedelta(days=1)).isoformat(), "max_score": 5}
    assert client.post(url, json=past, headers=teacher.auth).status_code == 422
    body = {"title": "ЛР2", "due_at": (clock.now() + timedelta(days=7)).isoformat(), "max_score": 10}
    assert client.post(url, json=body, headers=teacher.auth).status_code == 201


def test_student_of_other_course_cannot_submit(client, make_user, assignment):
    stranger = make_user("STUDENT")
    r = client.post(f"/api/v1/assignments/{assignment.id}/submissions", json={"text": "x"},
                    headers={**stranger.auth, "Idempotency-Key": "s"})
    assert r.status_code == 403
