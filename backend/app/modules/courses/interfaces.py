"""Те, що модуль courses надає іншим модулям: перевірку доступу до курсу."""
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import forbidden, not_found
from app.modules.courses.models import Course, Enrollment


class CourseAccess(Protocol):
    def is_enrolled(self, user_id: int, course_id: int) -> bool: ...
    def course_role(self, user_id: int, course_id: int) -> str | None: ...
    def student_ids(self, course_id: int) -> list[int]: ...
    def teacher_ids(self, course_id: int) -> list[int]: ...
    def course_ids(self, user_id: int) -> list[int]: ...
    def course_title(self, course_id: int) -> str: ...


class SqlCourseAccess:
    def __init__(self, session: Session):
        self.session = session

    def course_role(self, user_id: int, course_id: int) -> str | None:
        return self.session.scalar(
            select(Enrollment.role).where(Enrollment.user_id == user_id, Enrollment.course_id == course_id)
        )

    def is_enrolled(self, user_id: int, course_id: int) -> bool:
        return self.course_role(user_id, course_id) is not None

    def _ids(self, course_id: int, role: str) -> list[int]:
        return list(self.session.scalars(
            select(Enrollment.user_id).where(Enrollment.course_id == course_id, Enrollment.role == role)
        ))

    def student_ids(self, course_id: int) -> list[int]:
        return self._ids(course_id, "STUDENT")

    def teacher_ids(self, course_id: int) -> list[int]:
        return self._ids(course_id, "TEACHER")

    def course_ids(self, user_id: int) -> list[int]:
        return list(self.session.scalars(select(Enrollment.course_id).where(Enrollment.user_id == user_id)))

    def course_title(self, course_id: int) -> str:
        course = self.session.get(Course, course_id)
        if course is None:
            raise not_found("Курс")
        return course.title


def require_course_role(access: CourseAccess, user, course_id: int, *roles: str) -> str:
    """Повертає роль користувача на курсі або кидає 403. Адміністратор має доступ до всього."""
    access.course_title(course_id)  # 404, якщо курсу немає
    if user.role == "ADMIN":
        return "ADMIN"
    role = access.course_role(user.id, course_id)
    if role is None:
        raise forbidden("COURSE_ACCESS_DENIED", "Ви не зараховані на цей курс")
    if roles and role not in roles:
        raise forbidden()
    return role
