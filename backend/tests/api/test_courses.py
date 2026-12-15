"""TC-02 – TC-04 (Єлізавета)."""
from datetime import timedelta

from tests.conftest import NOW


def test_admin_creates_course_with_teacher(client, admin, teacher):
    r = client.post("/api/v1/courses", json={"title": "Бази даних", "teacher_id": teacher.id}, headers=admin.auth)
    assert r.status_code == 201
    mine = client.get("/api/v1/courses", headers=teacher.auth).json()
    assert [c["title"] for c in mine] == ["Бази даних"]
    assert mine[0]["my_role"] == "TEACHER"


def test_enroll_group_without_duplicates(client, admin, make_course, make_user, make_group):
    """TC-02: зарахування групи; повторне зарахування не дублюється."""
    gid = make_group()
    s1, s2 = make_user("STUDENT", group_id=gid), make_user("STUDENT", group_id=gid)
    course = make_course(students=[s1])
    url = f"/api/v1/courses/{course.id}/enrollments"
    r = client.post(url, json={"group_id": gid}, headers=admin.auth)
    assert r.json() == {"added": 1, "skipped": 1}
    r2 = client.post(url, json={"group_id": gid}, headers=admin.auth)
    assert r2.json() == {"added": 0, "skipped": 2}
    assert client.get(f"/api/v1/courses/{course.id}", headers=s2.auth).status_code == 200


def test_future_material_hidden_from_student(client, course, teacher, student):
    """TC-03: матеріал з майбутньою датою не видно студенту."""
    sec = client.post(f"/api/v1/courses/{course.id}/sections", json={"title": "Тиждень 3"},
                      headers=teacher.auth).json()
    url = f"/api/v1/sections/{sec['id']}/materials"
    client.post(url, json={"title": "Відкрито", "kind": "TEXT", "body": "..."}, headers=teacher.auth)
    later = (NOW + timedelta(days=2)).isoformat()
    client.post(url, json={"title": "Пізніше", "kind": "TEXT", "body": "...", "visible_from": later},
                headers=teacher.auth)

    as_student = client.get(f"/api/v1/courses/{course.id}", headers=student.auth).json()
    as_teacher = client.get(f"/api/v1/courses/{course.id}", headers=teacher.auth).json()
    assert [m["title"] for m in as_student["sections"][0]["materials"]] == ["Відкрито"]
    assert len(as_teacher["sections"][0]["materials"]) == 2


def test_foreign_course_forbidden(client, make_course, student):
    """TC-04: студент не відкриває чужий курс."""
    foreign = make_course(title="Чужий курс")  # не зарахований
    url = f"/api/v1/courses/{foreign.id}"
    r = client.get(url, headers=student.auth)
    assert r.status_code == 403
    assert r.json()["error"] == "COURSE_ACCESS_DENIED"


def test_student_cannot_add_section(client, course, student):
    r = client.post(f"/api/v1/courses/{course.id}/sections", json={"title": "x"}, headers=student.auth)
    assert r.status_code == 403


def test_file_material_flow(client, course, teacher, student):
    sec = client.post(f"/api/v1/courses/{course.id}/sections", json={"title": "Тиждень 1"},
                      headers=teacher.auth).json()
    up = client.post(f"/api/v1/sections/{sec['id']}/materials/upload-url",
                     json={"file_name": "лекція 1.pdf", "size": 1000}, headers=teacher.auth).json()
    m = client.post(f"/api/v1/sections/{sec['id']}/materials",
                    json={"title": "Лекція 1", "kind": "FILE", "file_key": up["file_key"], "file_name": "lecture.pdf"},
                    headers=teacher.auth)
    assert m.status_code == 201
    d = client.get(f"/api/v1/materials/{m.json()['id']}/download", headers=student.auth)
    assert d.json()["url"].startswith("memory://download/materials/")


def test_too_large_file_rejected(client, course, teacher):
    sec = client.post(f"/api/v1/courses/{course.id}/sections", json={"title": "T"}, headers=teacher.auth).json()
    r = client.post(f"/api/v1/sections/{sec['id']}/materials/upload-url",
                    json={"file_name": "big.zip", "size": 51 * 1024 * 1024}, headers=teacher.auth)
    assert r.status_code == 413


def test_members_list(client, course, teacher):
    r = client.get(f"/api/v1/courses/{course.id}/members", headers=teacher.auth)
    assert {m["role"] for m in r.json()} == {"TEACHER", "STUDENT"}
