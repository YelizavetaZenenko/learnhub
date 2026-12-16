from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.clock import Clock, as_utc
from app.core.errors import AppError, not_found
from app.core.events import DomainEvent, NotificationPublisher
from app.modules.assessments.interfaces import AssessmentReader
from app.modules.auth.interfaces import User
from app.modules.communication.handlers import notify
from app.modules.communication.models import Announcement, AuditLog, Comment, Notification, NotificationPrefs
from app.modules.communication.schemas import (
    DEFAULT_EMAIL_TYPES,
    NOTIFICATION_TYPES,
    Analytics,
    AnnouncementOut,
    AssignmentStat,
    AuditOut,
    CalendarItem,
    CommentOut,
    NotificationList,
    NotificationOut,
    StudentFlag,
)
from app.modules.courses.interfaces import SqlCourseAccess, require_course_role

INACTIVE_DAYS = 7


class CommunicationService:
    def __init__(self, db: Session, publisher: NotificationPublisher, clock: Clock):
        self.db = db
        self.publisher = publisher
        self.clock = clock
        self.access = SqlCourseAccess(db)
        self.reader = AssessmentReader(db)

    # ---------- оголошення ----------
    def announcements(self, user: User, course_id: int) -> list[AnnouncementOut]:
        require_course_role(self.access, user, course_id)
        rows = self.db.execute(select(Announcement, User.full_name).join(User, User.id == Announcement.author_id)
                               .where(Announcement.course_id == course_id).order_by(Announcement.id.desc())).all()
        return [AnnouncementOut(id=a.id, course_id=a.course_id, title=a.title, body=a.body, author_name=n,
                                created_at=a.created_at) for a, n in rows]

    def announce(self, user: User, course_id: int, title: str, body: str) -> AnnouncementOut:
        require_course_role(self.access, user, course_id, "TEACHER")
        a = Announcement(course_id=course_id, author_id=user.id, title=title, body=body)
        self.db.add(a)
        self.db.commit()
        self.publisher.publish(DomainEvent("announcement.created", {
            "course_id": course_id, "title": title, "body": body}))
        return AnnouncementOut(id=a.id, course_id=course_id, title=title, body=body, author_name=user.full_name,
                               created_at=a.created_at)

    # ---------- коментарі ----------
    def _assignment_course(self, user: User, assignment_id: int) -> int:
        course_id = self.reader.assignment_course_id(assignment_id)
        if course_id is None:
            raise not_found("Завдання")
        require_course_role(self.access, user, course_id)
        return course_id

    def comments(self, user: User, assignment_id: int) -> list[CommentOut]:
        self._assignment_course(user, assignment_id)
        rows = self.db.execute(select(Comment, User).join(User, User.id == Comment.author_id)
                               .where(Comment.assignment_id == assignment_id).order_by(Comment.id)).all()
        return [CommentOut(id=c.id, author_name=u.full_name, author_role=u.role, body=c.body,
                           created_at=c.created_at) for c, u in rows]

    def add_comment(self, user: User, assignment_id: int, body: str) -> CommentOut:
        self._assignment_course(user, assignment_id)
        c = Comment(assignment_id=assignment_id, author_id=user.id, body=body)
        self.db.add(c)
        self.db.commit()
        return CommentOut(id=c.id, author_name=user.full_name, author_role=user.role, body=body,
                          created_at=c.created_at)

    # ---------- сповіщення ----------
    def notifications(self, user: User, limit: int = 50) -> NotificationList:
        items = self.db.scalars(select(Notification).where(Notification.user_id == user.id)
                                .order_by(Notification.id.desc()).limit(limit)).all()
        unread = self.db.scalar(select(func.count()).where(Notification.user_id == user.id,
                                                           Notification.is_read.is_(False))) or 0
        return NotificationList(unread=unread, items=[NotificationOut.model_validate(n) for n in items])

    def mark_read(self, user: User, notification_id: int | None) -> None:
        q = update(Notification).where(Notification.user_id == user.id)
        if notification_id is not None:
            q = q.where(Notification.id == notification_id)
        self.db.execute(q.values(is_read=True))
        self.db.commit()

    def prefs(self, user: User) -> list[str]:
        p = self.db.get(NotificationPrefs, user.id)
        return list(p.email_types) if p else list(DEFAULT_EMAIL_TYPES)

    def set_prefs(self, user: User, types: list[str]) -> list[str]:
        bad = [t for t in types if t not in NOTIFICATION_TYPES]
        if bad:
            raise AppError(422, "UNKNOWN_TYPE", f"Невідомий тип сповіщення: {bad[0]}")
        p = self.db.get(NotificationPrefs, user.id)
        if p is None:
            self.db.add(NotificationPrefs(user_id=user.id, email_types=types))
        else:
            p.email_types = types
        self.db.commit()
        return types

    # ---------- календар ----------
    def calendar(self, user: User) -> list[CalendarItem]:
        course_ids = self.access.course_ids(user.id)
        titles = {cid: self.access.course_title(cid) for cid in course_ids}
        items = []
        for d in self.reader.deadlines(course_ids, user.id):
            link = f"/assignments/{d.id}" if d.kind == "ASSIGNMENT" else f"/quizzes/{d.id}"
            items.append(CalendarItem(kind=d.kind, id=d.id, course_id=d.course_id, course_title=titles[d.course_id],
                                      title=d.title, due_at=d.due_at, done=d.done, link=link))
        return items

    # ---------- аналітика ----------
    def analytics(self, user: User, course_id: int) -> Analytics:
        require_course_role(self.access, user, course_id, "TEACHER")
        student_ids = self.access.student_ids(course_id)
        stats = self.reader.course_stats(course_id, student_ids)
        now = self.clock.now()
        total = len(student_ids)
        assignments = [AssignmentStat(
            assignment_id=s.assignment_id, title=s.title, due_at=s.due_at, submitted=s.submitted, total=total,
            rate=round(s.submitted / total, 3) if total else 0.0,
            avg_score=round(s.avg_score, 1) if s.avg_score is not None else None, max_score=s.max_score,
        ) for s in stats]
        at_risk = []
        for sid in student_ids:
            st = self.db.get(User, sid)
            seen = as_utc(st.last_seen_at) if st.last_seen_at else None
            days = (now - seen).days if seen else None
            missing = [s.title for s in stats if s.due_at < now and sid in s.missing_student_ids]
            inactive = seen is None or now - seen > timedelta(days=INACTIVE_DAYS)
            if inactive or missing:
                at_risk.append(StudentFlag(user_id=sid, full_name=st.full_name, last_seen_at=seen,
                                           days_inactive=days, missing=missing))
        at_risk.sort(key=lambda f: (-(len(f.missing)), -(f.days_inactive or 10_000)))
        avg_rate = round(sum(a.rate for a in assignments) / len(assignments), 3) if assignments else 0.0
        return Analytics(students=total, avg_rate=avg_rate, assignments=assignments, at_risk=at_risk)

    def remind(self, user: User, course_id: int, user_ids: list[int], message: str) -> int:
        require_course_role(self.access, user, course_id, "TEACHER")
        allowed = set(self.access.student_ids(course_id))
        targets = [u for u in user_ids if u in allowed]
        title = f"Нагадування від викладача: {self.access.course_title(course_id)}"
        return notify(self.db, targets, "teacher.reminder", title, message, f"/courses/{course_id}")

    # ---------- журнал дій ----------
    def audit(self, limit: int, user_id: int | None) -> list[AuditOut]:
        q = select(AuditLog, User.full_name).outerjoin(User, User.id == AuditLog.user_id)
        if user_id is not None:
            q = q.where(AuditLog.user_id == user_id)
        rows = self.db.execute(q.order_by(AuditLog.id.desc()).limit(limit)).all()
        out = []
        for a, name in rows:
            o = AuditOut.model_validate(a)
            o.user_name = name
            out.append(o)
        return out
