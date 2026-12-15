"""Те, що модуль assessments надає іншим модулям: дедлайни і статистику курсу (лише читання)."""
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.clock import as_utc
from app.modules.assessments.models import AssignmentRow, GradeRow, QuizRow, SubmissionRow


@dataclass
class Deadline:
    kind: str  # ASSIGNMENT | QUIZ
    id: int
    course_id: int
    title: str
    due_at: datetime
    done: bool


@dataclass
class AssignmentStats:
    assignment_id: int
    title: str
    due_at: datetime
    submitted: int
    avg_score: float | None
    max_score: int
    missing_student_ids: list[int]


class AssessmentReader:
    def __init__(self, db: Session):
        self.db = db

    def deadlines(self, course_ids: list[int], student_id: int) -> list[Deadline]:
        if not course_ids:
            return []
        out = []
        for a in self.db.scalars(select(AssignmentRow).where(AssignmentRow.course_id.in_(course_ids))):
            done = self.db.scalar(select(func.count()).where(
                SubmissionRow.assignment_id == a.id, SubmissionRow.student_id == student_id)) or 0
            out.append(Deadline("ASSIGNMENT", a.id, a.course_id, a.title, as_utc(a.due_at), done > 0))
        for q in self.db.scalars(select(QuizRow).where(QuizRow.course_id.in_(course_ids),
                                                       QuizRow.closes_at.is_not(None))):
            out.append(Deadline("QUIZ", q.id, q.course_id, q.title, as_utc(q.closes_at), False))
        return sorted(out, key=lambda d: d.due_at)

    def course_stats(self, course_id: int, student_ids: list[int]) -> list[AssignmentStats]:
        res = []
        for a in self.db.scalars(select(AssignmentRow).where(AssignmentRow.course_id == course_id)
                                 .order_by(AssignmentRow.due_at)):
            done = set(self.db.scalars(select(SubmissionRow.student_id).where(SubmissionRow.assignment_id == a.id)))
            avg = self.db.scalar(select(func.avg(GradeRow.score)).join(
                SubmissionRow, SubmissionRow.id == GradeRow.submission_id).where(SubmissionRow.assignment_id == a.id))
            res.append(AssignmentStats(a.id, a.title, as_utc(a.due_at), len(done & set(student_ids)),
                                       float(avg) if avg is not None else None, a.max_score,
                                       [s for s in student_ids if s not in done]))
        return res

    def assignment_course_id(self, assignment_id: int) -> int | None:
        return self.db.scalar(select(AssignmentRow.course_id).where(AssignmentRow.id == assignment_id))

    def due_between(self, start: datetime, end: datetime) -> list[AssignmentRow]:
        return list(self.db.scalars(select(AssignmentRow).where(AssignmentRow.due_at > start,
                                                                AssignmentRow.due_at <= end)))

    def submitted_student_ids(self, assignment_id: int) -> set[int]:
        return set(self.db.scalars(select(SubmissionRow.student_id).where(
            SubmissionRow.assignment_id == assignment_id)))
