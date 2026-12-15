"""Тести з таймером і журнал оцінок (Михайло)."""
from datetime import timedelta


def test_quiz_flow_with_auto_check(client, student, quiz):
    att = client.post(f"/api/v1/quizzes/{quiz.id}/attempts", headers=student.auth).json()
    assert att["seconds_left"] == 600
    q1, q2 = att["questions"]
    assert "correct" not in q1
    client.put(f"/api/v1/attempts/{att['id']}/answers/{q1['id']}", json={"value": 1}, headers=student.auth)
    client.put(f"/api/v1/attempts/{att['id']}/answers/{q2['id']}", json={"value": "adr"}, headers=student.auth)
    done = client.post(f"/api/v1/attempts/{att['id']}/finish", headers=student.auth).json()
    assert done["score"] == 3 and done["max_points"] == 3


def test_reload_continues_same_attempt(client, student, quiz, clock):
    first = client.post(f"/api/v1/quizzes/{quiz.id}/attempts", headers=student.auth).json()
    clock.advance(minutes=4)
    again = client.post(f"/api/v1/quizzes/{quiz.id}/attempts", headers=student.auth).json()
    assert again["id"] == first["id"]
    assert again["seconds_left"] == 360


def test_answer_after_deadline_rejected(client, student, quiz, clock):
    """TC-08 / NFR-06: відповідь після кінцевого часу не приймається."""
    att = client.post(f"/api/v1/quizzes/{quiz.id}/attempts", headers=student.auth).json()
    qid = att["questions"][0]["id"]
    client.put(f"/api/v1/attempts/{att['id']}/answers/{qid}", json={"value": 1}, headers=student.auth)
    clock.advance(minutes=10, seconds=1)
    r = client.put(f"/api/v1/attempts/{att['id']}/answers/{qid}", json={"value": 0}, headers=student.auth)
    assert r.status_code == 409
    result = client.get(f"/api/v1/attempts/{att['id']}", headers=student.auth).json()
    assert result["finished_at"] is not None and result["score"] == 1


def test_attempts_limit(client, student, quiz):
    for _ in range(2):
        a = client.post(f"/api/v1/quizzes/{quiz.id}/attempts", headers=student.auth).json()
        client.post(f"/api/v1/attempts/{a['id']}/finish", headers=student.auth)
    r = client.post(f"/api/v1/quizzes/{quiz.id}/attempts", headers=student.auth)
    assert r.status_code == 409


def test_teacher_creates_quiz_with_validation(client, teacher, course, clock):
    url = f"/api/v1/courses/{course.id}/quizzes"
    bad = {"title": "T", "time_limit_min": 5,
           "questions": [{"type": "SINGLE", "text": "?", "options": ["a"], "correct": [0]}]}
    assert client.post(url, json=bad, headers=teacher.auth).status_code == 422
    good = {"title": "T", "time_limit_min": 5, "closes_at": (clock.now() + timedelta(days=1)).isoformat(),
            "questions": [{"type": "MULTIPLE", "text": "?", "options": ["a", "b", "c"], "correct": [0, 2],
                           "points": 2}]}
    r = client.post(url, json=good, headers=teacher.auth)
    assert r.status_code == 201 and r.json()["max_points"] == 2


def test_gradebook_and_csv(client, teacher, student, quiz):
    a = client.post(f"/api/v1/quizzes/{quiz.id}/attempts", headers=student.auth).json()
    client.put(f"/api/v1/attempts/{a['id']}/answers/{a['questions'][0]['id']}", json={"value": 1},
               headers=student.auth)
    client.post(f"/api/v1/attempts/{a['id']}/finish", headers=student.auth)
    gb = client.get(f"/api/v1/courses/{quiz.course_id}/gradebook", headers=teacher.auth).json()
    assert gb["rows"][0]["scores"][f"q{quiz.id}"] == 1
    csv = client.get(f"/api/v1/courses/{quiz.course_id}/gradebook",
                     headers={**teacher.auth, "Accept": "text/csv"})
    assert csv.headers["content-type"].startswith("text/csv")
    assert "Ігор Мельник" in csv.text
    assert client.get(f"/api/v1/courses/{quiz.course_id}/gradebook",
                      headers={**student.auth, "Accept": "text/csv"}).status_code == 403
