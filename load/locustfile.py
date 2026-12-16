"""Навантажувальні тести NFR-01 і NFR-02.

Запуск (система піднята в Docker Compose з демо-даними):
    pip install locust requests
    locust -f load/locustfile.py --host http://localhost --users 1000 --spawn-rate 50 --run-time 10m --headless

NFR-01 — StudentReading: перегляд курсу і журналу, критерій p95 ≤ 500 мс, помилок < 1%.
NFR-02 — StudentBeforeDeadline: пік здач з файлом 1–20 МБ, 0 помилок і 0 дублікатів.
"""
import itertools
import os
import random
from uuid import uuid4

import requests
from locust import HttpUser, between, task

# демо-студенти з python -m app.seed: student@test.ua, student2@test.ua … student10@test.ua
STUDENTS = itertools.cycle(["student@test.ua"] + [f"student{i}@test.ua" for i in range(2, 11)])
PASSWORD = "password123"
COURSE_ID = int(os.getenv("COURSE_ID", "1"))
ASSIGNMENT_ID = int(os.getenv("ASSIGNMENT_ID", "2"))


def login(client, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD}, name="/auth/login")
    return r.json()["access_token"]


def random_file(min_mb: int, max_mb: int) -> bytes:
    return os.urandom(random.randint(min_mb, max_mb) * 1024 * 1024)


class StudentReading(HttpUser):
    """NFR-01: звичайне навантаження — перегляд курсу, завдань і оцінок."""

    weight = 9
    wait_time = between(1, 3)

    def on_start(self):
        self.token = login(self.client, next(STUDENTS))

    def auth(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"}

    @task(3)
    def open_course(self):
        self.client.get(f"/api/v1/courses/{COURSE_ID}", headers=self.auth(), name="/courses/{id}")

    @task(2)
    def assignments(self):
        self.client.get(f"/api/v1/courses/{COURSE_ID}/assignments", headers=self.auth(), name="/courses/{id}/assignments")

    @task(1)
    def gradebook(self):
        self.client.get(f"/api/v1/courses/{COURSE_ID}/gradebook", headers=self.auth(), name="/courses/{id}/gradebook")

    @task(1)
    def notifications(self):
        self.client.get("/api/v1/notifications", headers=self.auth(), name="/notifications")


class StudentBeforeDeadline(HttpUser):
    """NFR-02: пік здач перед дедлайном."""

    weight = 1
    wait_time = between(1, 3)

    def on_start(self):
        self.token = login(self.client, next(STUDENTS))

    def auth(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"}

    @task(3)
    def open_course(self):
        self.client.get(f"/api/v1/courses/{COURSE_ID}", headers=self.auth(), name="/courses/{id}")

    @task(1)
    def submit(self):
        data = random_file(1, 20)
        up = self.client.post(f"/api/v1/assignments/{ASSIGNMENT_ID}/upload-url",
                              json={"file_name": "report.pdf", "size": len(data)},
                              headers=self.auth(), name="/assignments/{id}/upload-url").json()
        requests.put(up["url"], data=data, timeout=120)
        self.client.post(f"/api/v1/assignments/{ASSIGNMENT_ID}/submissions",
                         json={"file_key": up["file_key"], "file_name": "report.pdf"},
                         headers={**self.auth(), "Idempotency-Key": uuid4().hex},
                         name="/assignments/{id}/submissions")
