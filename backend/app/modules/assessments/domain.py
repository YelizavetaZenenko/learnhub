"""Бізнес-правила оцінювання. Не залежать від бази даних і веб-фреймворку."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from app.core.errors import AppError


@dataclass
class Assignment:
    id: int
    course_id: int
    title: str
    due_at: datetime
    max_score: int

    def is_late(self, at: datetime) -> bool:
        return at > self.due_at


@dataclass
class Grade:
    score: int
    feedback: str = ""

    def validate(self, max_score: int) -> None:
        if self.score < 0 or self.score > max_score:
            raise AppError(422, "SCORE_OUT_OF_RANGE", f"Бал має бути від 0 до {max_score}")


class QuestionType(StrEnum):
    SINGLE = "SINGLE"
    MULTIPLE = "MULTIPLE"
    SHORT = "SHORT"


@dataclass
class Question:
    id: int
    type: QuestionType
    options: list[str]
    correct: list[int] | str
    points: int

    def check(self, value) -> int:
        """Повертає кількість балів за відповідь."""
        if value is None:
            return 0
        if self.type == QuestionType.SINGLE:
            return self.points if isinstance(self.correct, list) and [value] == self.correct else 0
        if self.type == QuestionType.MULTIPLE:
            return self.points if sorted(value) == sorted(self.correct) else 0
        expected = str(self.correct).strip().lower()
        return self.points if str(value).strip().lower() == expected else 0


@dataclass
class Quiz:
    id: int
    time_limit_min: int
    max_attempts: int
    opens_at: datetime | None = None
    closes_at: datetime | None = None

    def can_start(self, used: int, now: datetime) -> bool:
        if self.opens_at and now < self.opens_at:
            return False
        if self.closes_at and now > self.closes_at:
            return False
        return used < self.max_attempts

    def deadline_for(self, started_at: datetime) -> datetime:
        """Кінцевий час рахує сервер; тест не може тривати довше, ніж закриття тесту."""
        deadline = started_at + timedelta(minutes=self.time_limit_min)
        return min(deadline, self.closes_at) if self.closes_at else deadline


@dataclass
class QuizAttempt:
    id: int
    started_at: datetime
    deadline_at: datetime
    finished_at: datetime | None = None
    score: int = 0

    def is_expired(self, now: datetime) -> bool:
        return now >= self.deadline_at

    def finish(self, now: datetime) -> None:
        if self.finished_at is not None:
            raise AppError(409, "ATTEMPT_FINISHED", "Спробу вже завершено")
        self.finished_at = min(now, self.deadline_at)
