from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

NOTIFICATION_TYPES = {
    "enrolled": "Зарахування на курс",
    "material.published": "Новий матеріал",
    "assignment.created": "Нове завдання",
    "submission.graded": "Нова оцінка",
    "announcement.created": "Оголошення",
    "deadline.reminder": "Нагадування про дедлайн",
    "teacher.reminder": "Нагадування від викладача",
}
DEFAULT_EMAIL_TYPES = ["submission.graded", "deadline.reminder", "announcement.created"]


class AnnouncementIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1)


class AnnouncementOut(BaseModel):
    id: int
    course_id: int
    title: str
    body: str
    author_name: str
    created_at: datetime


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=5000)


class CommentOut(BaseModel):
    id: int
    author_name: str
    author_role: str
    body: str
    created_at: datetime


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: str
    title: str
    body: str
    link: str | None
    is_read: bool
    created_at: datetime


class NotificationList(BaseModel):
    unread: int
    items: list[NotificationOut]


class PrefsOut(BaseModel):
    email_types: list[str]
    available: dict[str, str] = NOTIFICATION_TYPES


class PrefsIn(BaseModel):
    email_types: list[str]


class CalendarItem(BaseModel):
    kind: str
    id: int
    course_id: int
    course_title: str
    title: str
    due_at: datetime
    done: bool
    link: str


class AssignmentStat(BaseModel):
    assignment_id: int
    title: str
    due_at: datetime
    submitted: int
    total: int
    rate: float
    avg_score: float | None
    max_score: int


class StudentFlag(BaseModel):
    user_id: int
    full_name: str
    last_seen_at: datetime | None
    days_inactive: int | None
    missing: list[str]


class Analytics(BaseModel):
    students: int
    avg_rate: float
    assignments: list[AssignmentStat]
    at_risk: list[StudentFlag]


class RemindIn(BaseModel):
    user_ids: list[int] = Field(min_length=1)
    message: str = Field(min_length=1, max_length=1000)


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    user_name: str | None = None
    action: str
    status: int
    ip: str | None
    created_at: datetime
