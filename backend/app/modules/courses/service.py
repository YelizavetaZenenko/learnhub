import re
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.clock import Clock, as_utc
from app.core.errors import AppError, not_found
from app.core.events import DomainEvent, NotificationPublisher
from app.infrastructure.storage import FileStorage, check_file
from app.modules.auth.models import StudentGroup, User
from app.modules.courses.interfaces import SqlCourseAccess, require_course_role
from app.modules.courses.models import Course, Enrollment, Material, Section
from app.modules.courses.schemas import (
    CourseDetail,
    CourseIn,
    CourseOut,
    EnrollIn,
    EnrollOut,
    MaterialIn,
    MaterialOut,
    MemberOut,
    SectionOut,
    UploadIn,
    UploadOut,
)


class CourseService:
    def __init__(self, db: Session, storage: FileStorage, publisher: NotificationPublisher, clock: Clock):
        self.db = db
        self.storage = storage
        self.publisher = publisher
        self.clock = clock
        self.access = SqlCourseAccess(db)

    # ---------- курси ----------
    def _course_out(self, course: Course, my_role: str | None) -> CourseOut:
        teachers = self.db.scalars(
            select(User.full_name).join(Enrollment, Enrollment.user_id == User.id)
            .where(Enrollment.course_id == course.id, Enrollment.role == "TEACHER")
        ).all()
        students = self.db.scalar(
            select(func.count()).where(Enrollment.course_id == course.id, Enrollment.role == "STUDENT")
        ) or 0
        return CourseOut(id=course.id, title=course.title, description=course.description,
                         my_role=my_role, teachers=list(teachers), students=students)

    def my_courses(self, user: User) -> list[CourseOut]:
        if user.role == "ADMIN":
            courses = self.db.scalars(select(Course).order_by(Course.title)).all()
            return [self._course_out(c, "ADMIN") for c in courses]
        rows = self.db.execute(
            select(Course, Enrollment.role).join(Enrollment, Enrollment.course_id == Course.id)
            .where(Enrollment.user_id == user.id).order_by(Course.title)
        ).all()
        return [self._course_out(c, r) for c, r in rows]

    def create_course(self, data: CourseIn) -> CourseOut:
        course = Course(title=data.title, description=data.description)
        self.db.add(course)
        self.db.flush()
        if data.teacher_id is not None:
            self._enroll_user(course.id, data.teacher_id, "TEACHER")
        self.db.commit()
        return self._course_out(course, "ADMIN")

    def get_course(self, user: User, course_id: int) -> CourseDetail:
        role = require_course_role(self.access, user, course_id)
        course = self.db.get(Course, course_id)
        now = self.clock.now()
        sees_all = role in ("TEACHER", "ADMIN")
        sections = []
        for s in course.sections:
            mats = []
            for m in s.materials:
                visible = m.visible_from is None or as_utc(m.visible_from) <= now
                if visible or sees_all:
                    out = MaterialOut.model_validate(m)
                    out.is_visible = visible
                    mats.append(out)
            sections.append(SectionOut(id=s.id, title=s.title, position=s.position, materials=mats))
        base = self._course_out(course, role)
        return CourseDetail(**base.model_dump(), sections=sections)

    # ---------- зарахування ----------
    def _enroll_user(self, course_id: int, user_id: int, role: str) -> bool:
        if self.db.get(User, user_id) is None:
            raise not_found("Користувача")
        if self.access.is_enrolled(user_id, course_id):
            return False
        self.db.add(Enrollment(course_id=course_id, user_id=user_id, role=role))
        return True

    def enroll(self, user: User, course_id: int, data: EnrollIn) -> EnrollOut:
        require_course_role(self.access, user, course_id, "TEACHER")
        if data.group_id is not None:
            if self.db.get(StudentGroup, data.group_id) is None:
                raise not_found("Групу")
            ids = list(self.db.scalars(select(User.id).where(User.group_id == data.group_id)))
        else:
            ids = [data.user_id]
        added = [uid for uid in ids if self._enroll_user(course_id, uid, data.role)]
        self.db.commit()
        if added:
            self.publisher.publish(DomainEvent("enrolled", {
                "course_id": course_id, "course_title": self.access.course_title(course_id), "user_ids": added,
            }))
        return EnrollOut(added=len(added), skipped=len(ids) - len(added))

    def members(self, user: User, course_id: int) -> list[MemberOut]:
        require_course_role(self.access, user, course_id, "TEACHER")
        rows = self.db.execute(
            select(User, Enrollment.role).join(Enrollment, Enrollment.user_id == User.id)
            .where(Enrollment.course_id == course_id).order_by(Enrollment.role, User.full_name)
        ).all()
        return [MemberOut(user_id=u.id, full_name=u.full_name, email=u.email, role=r,
                          group_name=u.group.name if u.group else None) for u, r in rows]

    # ---------- розділи ----------
    def add_section(self, user: User, course_id: int, title: str, position: int | None) -> Section:
        require_course_role(self.access, user, course_id, "TEACHER")
        if position is None:
            position = (self.db.scalar(select(func.max(Section.position)).where(Section.course_id == course_id))
                        or 0) + 1
        s = Section(course_id=course_id, title=title, position=position)
        self.db.add(s)
        self.db.commit()
        return s

    def _section_for_teacher(self, user: User, section_id: int) -> Section:
        s = self.db.get(Section, section_id)
        if s is None:
            raise not_found("Розділ")
        require_course_role(self.access, user, s.course_id, "TEACHER")
        return s

    def patch_section(self, user: User, section_id: int, title: str | None, position: int | None) -> Section:
        s = self._section_for_teacher(user, section_id)
        if title is not None:
            s.title = title
        if position is not None:
            s.position = position
        self.db.commit()
        return s

    # ---------- матеріали ----------
    def material_upload_url(self, user: User, section_id: int, data: UploadIn) -> UploadOut:
        s = self._section_for_teacher(user, section_id)
        check_file(data.size)
        safe = re.sub(r"[^\w.\-]+", "_", data.file_name)[-100:]
        key = f"materials/{s.course_id}/{uuid.uuid4().hex}-{safe}"
        return UploadOut(url=self.storage.upload_url(key, data.size, data.content_type), file_key=key)

    def add_material(self, user: User, section_id: int, data: MaterialIn) -> MaterialOut:
        s = self._section_for_teacher(user, section_id)
        if data.kind == "FILE":
            if not data.file_key or not data.file_key.startswith(f"materials/{s.course_id}/"):
                raise AppError(422, "FILE_REQUIRED", "Спочатку завантажте файл")
            if not self.storage.exists(data.file_key):
                raise AppError(422, "FILE_NOT_UPLOADED", "Файл не завантажено")
        if data.kind == "LINK" and not data.url:
            raise AppError(422, "URL_REQUIRED", "Вкажіть посилання")
        m = Material(section_id=section_id, **data.model_dump())
        self.db.add(m)
        self.db.commit()
        self.publisher.publish(DomainEvent("material.published", {
            "course_id": s.course_id, "course_title": self.access.course_title(s.course_id),
            "material_id": m.id, "title": m.title,
            "visible_from": m.visible_from.isoformat() if m.visible_from else None,
        }))
        out = MaterialOut.model_validate(m)
        out.is_visible = m.visible_from is None or as_utc(m.visible_from) <= self.clock.now()
        return out

    def _material(self, user: User, material_id: int) -> tuple[Material, Section, str]:
        m = self.db.get(Material, material_id)
        if m is None:
            raise not_found("Матеріал")
        s = self.db.get(Section, m.section_id)
        role = require_course_role(self.access, user, s.course_id)
        if role == "STUDENT" and m.visible_from is not None and as_utc(m.visible_from) > self.clock.now():
            raise not_found("Матеріал")
        return m, s, role

    def material_download(self, user: User, material_id: int) -> str:
        m, _, _ = self._material(user, material_id)
        if not m.file_key:
            raise AppError(422, "NO_FILE", "Матеріал не містить файлу")
        return self.storage.download_url(m.file_key, m.file_name)

    def delete_material(self, user: User, material_id: int) -> None:
        m, s, role = self._material(user, material_id)
        if role not in ("TEACHER", "ADMIN"):
            raise AppError(403, "FORBIDDEN", "Недостатньо прав")
        self.db.delete(m)
        self.db.commit()
