from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AssignmentIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    due_at: datetime
    max_score: int = Field(gt=0, le=1000)


class AssignmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    title: str
    description: str
    due_at: datetime
    max_score: int
    my_status: str | None = None  # для студента: NOT_SUBMITTED | SUBMITTED | LATE | GRADED
    my_score: int | None = None
    submitted: int | None = None  # для викладача: кількість студентів, що здали


class UploadIn(BaseModel):
    file_name: str = Field(min_length=1, max_length=255)
    size: int = Field(gt=0)
    content_type: str = "application/octet-stream"


class UploadOut(BaseModel):
    url: str
    file_key: str


class SubmissionIn(BaseModel):
    file_key: str | None = None
    file_name: str | None = None
    text: str | None = Field(default=None, max_length=10000)

    @model_validator(mode="after")
    def not_empty(self):
        if not self.file_key and not (self.text and self.text.strip()):
            raise ValueError("додайте файл або текст")
        return self


class GradeOut(BaseModel):
    score: int
    feedback: str
    graded_at: datetime


class SubmissionOut(BaseModel):
    id: int
    assignment_id: int
    student_id: int
    student_name: str | None = None
    attempt_no: int
    file_name: str | None
    text: str | None
    submitted_at: datetime
    is_late: bool
    status: str
    grade: GradeOut | None = None


class GradeIn(BaseModel):
    score: int
    feedback: str = ""


class QuestionIn(BaseModel):
    type: str = Field(pattern="^(SINGLE|MULTIPLE|SHORT)$")
    text: str = Field(min_length=1)
    options: list[str] = []
    correct: Any
    points: int = Field(default=1, gt=0)


class QuizIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    time_limit_min: int = Field(gt=0, le=600)
    max_attempts: int = Field(default=1, gt=0, le=10)
    opens_at: datetime | None = None
    closes_at: datetime | None = None
    questions: list[QuestionIn] = Field(min_length=1)


class QuestionOut(BaseModel):
    id: int
    type: str
    text: str
    options: list[str]
    points: int


class QuizOut(BaseModel):
    id: int
    course_id: int
    title: str
    time_limit_min: int
    max_attempts: int
    opens_at: datetime | None
    closes_at: datetime | None
    questions_count: int
    max_points: int
    attempts_used: int | None = None
    best_score: int | None = None
    active_attempt_id: int | None = None


class AttemptOut(BaseModel):
    id: int
    quiz_id: int
    quiz_title: str
    started_at: datetime
    deadline_at: datetime
    finished_at: datetime | None
    seconds_left: int
    score: int | None
    max_points: int
    questions: list[QuestionOut]
    answers: dict[int, Any]


class AnswerIn(BaseModel):
    value: Any


class GradebookRow(BaseModel):
    student_id: int
    student_name: str
    scores: dict[str, int | None]
    total: int


class Gradebook(BaseModel):
    columns: list[dict]
    rows: list[GradebookRow]
