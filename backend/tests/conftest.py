"""Спільні фікстури тестів.

За замовчуванням тести працюють з SQLite-файлом; у CI — з PostgreSQL (змінна DATABASE_URL).
"""
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from itertools import count

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.pop("REDIS_URL", None)
os.environ.pop("SMTP_HOST", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.clock import FixedClock, get_clock  # noqa: E402
from app.core.db import SessionLocal, engine  # noqa: E402
from app.core.events import FakeNotificationPublisher  # noqa: E402
from app.core.security import create_token, hash_password  # noqa: E402
from app.infrastructure.storage import InMemoryFileStorage  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import load_all_models  # noqa: E402
from app.modules.auth.models import StudentGroup, User  # noqa: E402
from app.modules.courses.models import Course, Enrollment  # noqa: E402

NOW = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
PASSWORD_HASH = hash_password("password123")
_seq = count(1)
Base = load_all_models()


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def _clean():
    yield
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())


@pytest.fixture
def db():
    with SessionLocal() as s:
        yield s


@pytest.fixture
def clock():
    return FixedClock(NOW)


@pytest.fixture
def storage():
    return InMemoryFileStorage()


@pytest.fixture
def publisher():
    try:
        from app.modules.communication.publisher import SyncNotificationPublisher
    except ModuleNotFoundError:
        return FakeNotificationPublisher()
    return SyncNotificationPublisher()


@pytest.fixture
def app(clock, storage, publisher):
    application = create_app()
    application.state.storage = storage
    application.state.publisher = publisher
    application.dependency_overrides[get_clock] = lambda: clock
    return application


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@dataclass
class TestUser:
    id: int
    email: str
    role: str

    @property
    def auth(self) -> dict:
        return {"Authorization": f"Bearer {create_token(self.id, self.role, 'access')}"}


@pytest.fixture
def make_user(db):
    def make(role: str = "STUDENT", name: str | None = None, group_id: int | None = None) -> TestUser:
        n = next(_seq)
        u = User(email=f"{role.lower()}{n}@test.ua", full_name=name or f"{role.title()} {n}",
                 password_hash=PASSWORD_HASH, role=role, group_id=group_id, last_seen_at=NOW)
        db.add(u)
        db.commit()
        return TestUser(u.id, u.email, u.role)

    return make


@pytest.fixture
def make_group(db):
    def make(name: str = "ПЗ-31") -> int:
        g = StudentGroup(name=f"{name}-{next(_seq)}")
        db.add(g)
        db.commit()
        return g.id

    return make


@pytest.fixture
def student(make_user):
    return make_user("STUDENT", "Ігор Мельник")


@pytest.fixture
def teacher(make_user):
    return make_user("TEACHER", "Олена Коваль")


@pytest.fixture
def admin(make_user):
    return make_user("ADMIN", "Адміністратор")


@pytest.fixture
def make_course(db):
    def make(title: str = "Архітектура ПЗ", teacher: TestUser | None = None,
             students: list[TestUser] = ()) -> Course:
        c = Course(title=title, description="")
        db.add(c)
        db.flush()
        if teacher:
            db.add(Enrollment(course_id=c.id, user_id=teacher.id, role="TEACHER"))
        for s in students:
            db.add(Enrollment(course_id=c.id, user_id=s.id, role="STUDENT"))
        db.commit()
        return c

    return make


@pytest.fixture
def course(make_course, teacher, student):
    return make_course(teacher=teacher, students=[student])
