"""TC-01 та керування користувачами (Єлізавета)."""


def test_login_with_correct_password(client, student):
    r = client.post("/api/v1/auth/login", json={"email": student.email, "password": "password123"})
    assert r.status_code == 200
    tokens = r.json()
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.json()["email"] == student.email


def test_login_with_wrong_password(client, student):
    r = client.post("/api/v1/auth/login", json={"email": student.email, "password": "wrong-pass"})
    assert r.status_code == 401
    assert r.json()["error"] == "INVALID_CREDENTIALS"


def test_refresh_returns_new_tokens(client, student):
    tokens = client.post("/api/v1/auth/login", json={"email": student.email, "password": "password123"}).json()
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["access_token"]}).status_code == 401


def test_request_without_token_is_401(client):
    assert client.get("/api/v1/courses").status_code == 401


def test_admin_creates_and_blocks_user(client, admin):
    body = {"email": "new@test.ua", "full_name": "Новий Студент", "password": "password123", "role": "STUDENT"}
    r = client.post("/api/v1/users", json=body, headers=admin.auth)
    assert r.status_code == 201
    assert client.post("/api/v1/users", json=body, headers=admin.auth).status_code == 409
    uid = r.json()["id"]
    assert client.patch(f"/api/v1/users/{uid}", json={"is_active": False}, headers=admin.auth).status_code == 200
    login = client.post("/api/v1/auth/login", json={"email": "new@test.ua", "password": "password123"})
    assert login.status_code == 401


def test_student_cannot_manage_users(client, student):
    assert client.get("/api/v1/users", headers=student.auth).status_code == 403


def test_groups(client, admin):
    r = client.post("/api/v1/groups", json={"name": "ПЗ-41"}, headers=admin.auth)
    assert r.status_code == 201
    groups = client.get("/api/v1/groups", headers=admin.auth).json()
    assert any(g["name"] == "ПЗ-41" for g in groups)
