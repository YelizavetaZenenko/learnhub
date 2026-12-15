from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.assessments import domain
from app.modules.assessments.models import (
    AnswerRow,
    AssignmentRow,
    GradeRow,
    QuestionRow,
    QuizAttemptRow,
    QuizRow,
    SubmissionRow,
)


class SubmissionRepository:
    def __init__(self, db: Session):
        self.db = db

    def assignment(self, assignment_id: int) -> AssignmentRow | None:
        return self.db.get(AssignmentRow, assignment_id)

    def by_idempotency_key(self, student_id: int, key: str) -> SubmissionRow | None:
        return self.db.scalar(select(SubmissionRow).where(
            SubmissionRow.student_id == student_id, SubmissionRow.idempotency_key == key))

    def next_attempt_no(self, assignment_id: int, student_id: int) -> int:
        n = self.db.scalar(select(func.max(SubmissionRow.attempt_no)).where(
            SubmissionRow.assignment_id == assignment_id, SubmissionRow.student_id == student_id))
        return (n or 0) + 1

    def student_submissions(self, assignment_id: int, student_id: int) -> list[SubmissionRow]:
        return list(self.db.scalars(select(SubmissionRow).where(
            SubmissionRow.assignment_id == assignment_id, SubmissionRow.student_id == student_id,
        ).order_by(SubmissionRow.attempt_no.desc())))

    def latest_per_student(self, assignment_id: int) -> list[SubmissionRow]:
        sub = (select(SubmissionRow.student_id, func.max(SubmissionRow.attempt_no).label("n"))
               .where(SubmissionRow.assignment_id == assignment_id)
               .group_by(SubmissionRow.student_id).subquery())
        return list(self.db.scalars(select(SubmissionRow).join(
            sub, (SubmissionRow.student_id == sub.c.student_id) & (SubmissionRow.attempt_no == sub.c.n)
        ).where(SubmissionRow.assignment_id == assignment_id).order_by(SubmissionRow.submitted_at)))

    def grade_for(self, submission_id: int) -> GradeRow | None:
        return self.db.scalar(select(GradeRow).where(GradeRow.submission_id == submission_id))


class QuizRepository:
    def __init__(self, db: Session):
        self.db = db

    def quiz(self, quiz_id: int) -> QuizRow | None:
        return self.db.get(QuizRow, quiz_id)

    def questions(self, quiz_id: int) -> list[QuestionRow]:
        return list(self.db.scalars(
            select(QuestionRow).where(QuestionRow.quiz_id == quiz_id).order_by(QuestionRow.position)))

    def attempts(self, quiz_id: int, student_id: int) -> list[QuizAttemptRow]:
        return list(self.db.scalars(select(QuizAttemptRow).where(
            QuizAttemptRow.quiz_id == quiz_id, QuizAttemptRow.student_id == student_id
        ).order_by(QuizAttemptRow.id)))

    def answers(self, attempt_id: int) -> list[AnswerRow]:
        return list(self.db.scalars(select(AnswerRow).where(AnswerRow.attempt_id == attempt_id)))

    def answer(self, attempt_id: int, question_id: int) -> AnswerRow | None:
        return self.db.scalar(select(AnswerRow).where(
            AnswerRow.attempt_id == attempt_id, AnswerRow.question_id == question_id))


def to_domain_question(q: QuestionRow) -> domain.Question:
    return domain.Question(id=q.id, type=domain.QuestionType(q.type), options=list(q.options or []),
                           correct=q.correct, points=q.points)  # type: ignore[arg-type]
