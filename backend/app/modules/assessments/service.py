import csv
import io
import re
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.clock import Clock, as_utc
from app.core.errors import AppError, forbidden, not_found
from app.core.events import DomainEvent, NotificationPublisher
from app.infrastructure.storage import FileStorage, check_file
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
from app.modules.assessments.repository import QuizRepository, SubmissionRepository, to_domain_question
from app.modules.assessments.schemas import (
    AssignmentIn,
    AssignmentOut,
    AttemptOut,
    Gradebook,
    GradebookRow,
    GradeOut,
    QuestionOut,
    QuizIn,
    QuizOut,
    SubmissionIn,
    SubmissionOut,
    UploadIn,
    UploadOut,
)
from app.modules.auth.interfaces import User
from app.modules.courses.interfaces import CourseAccess, require_course_role


def _assignment_domain(a: AssignmentRow) -> domain.Assignment:
    return domain.Assignment(id=a.id, course_id=a.course_id, title=a.title, due_at=as_utc(a.due_at),
                             max_score=a.max_score)


class SubmissionService:
    def __init__(self, repo: SubmissionRepository, access: CourseAccess, storage: FileStorage,
                 notifier: NotificationPublisher, clock: Clock):
        self.repo = repo
        self.db = repo.db
        self.access = access
        self.storage = storage
        self.notifier = notifier
        self.clock = clock

    # ---------- завдання ----------
    def _status(self, a: AssignmentRow, student_id: int) -> tuple[str, int | None]:
        subs = self.repo.student_submissions(a.id, student_id)
        if not subs:
            return "NOT_SUBMITTED", None
        g = self.repo.grade_for(subs[0].id)
        if g:
            return "GRADED", g.score
        return ("LATE" if subs[0].is_late else "SUBMITTED"), None

    def _out(self, a: AssignmentRow, user: User, role: str) -> AssignmentOut:
        out = AssignmentOut.model_validate(a)
        if role == "STUDENT":
            out.my_status, out.my_score = self._status(a, user.id)
        else:
            out.submitted = len(self.repo.latest_per_student(a.id))
        return out

    def list_assignments(self, user: User, course_id: int) -> list[AssignmentOut]:
        role = require_course_role(self.access, user, course_id)
        rows = self.db.scalars(select(AssignmentRow).where(AssignmentRow.course_id == course_id)
                               .order_by(AssignmentRow.due_at))
        return [self._out(a, user, role) for a in rows]

    def create_assignment(self, user: User, course_id: int, data: AssignmentIn) -> AssignmentOut:
        require_course_role(self.access, user, course_id, "TEACHER")
        if as_utc(data.due_at) <= self.clock.now():
            raise AppError(422, "DUE_IN_PAST", "Дедлайн не може бути в минулому")
        a = AssignmentRow(course_id=course_id, **data.model_dump())
        self.db.add(a)
        self.db.commit()
        self.notifier.publish(DomainEvent("assignment.created", {
            "course_id": course_id, "course_title": self.access.course_title(course_id),
            "assignment_id": a.id, "title": a.title, "due_at": as_utc(a.due_at).isoformat(),
        }))
        return self._out(a, user, "TEACHER")

    def _assignment(self, user: User, assignment_id: int, *roles: str) -> tuple[AssignmentRow, str]:
        a = self.repo.assignment(assignment_id)
        if a is None:
            raise not_found("Завдання")
        return a, require_course_role(self.access, user, a.course_id, *roles)

    def get_assignment(self, user: User, assignment_id: int) -> AssignmentOut:
        a, role = self._assignment(user, assignment_id)
        return self._out(a, user, role)

    # ---------- здача ----------
    def upload_url(self, user: User, assignment_id: int, data: UploadIn) -> UploadOut:
        a, _ = self._assignment(user, assignment_id, "STUDENT")
        check_file(data.size)
        safe = re.sub(r"[^\w.\-]+", "_", data.file_name)[-100:]
        key = f"subs/{a.id}/{user.id}/{uuid.uuid4().hex}-{safe}"
        return UploadOut(url=self.storage.upload_url(key, data.size, data.content_type), file_key=key)

    def submit(self, assignment_id: int, student: User, data: SubmissionIn,
               idem_key: str) -> tuple[SubmissionOut, bool]:
        """Повертає (здача, створена_зараз). Повторний запит з тим самим ключем не створює дубліката."""
        a, _ = self._assignment(student, assignment_id, "STUDENT")
        existing = self.repo.by_idempotency_key(student.id, idem_key)
        if existing is not None:
            return self.to_out(existing), False
        if data.file_key:
            if not data.file_key.startswith("subs/") or not self.storage.exists(data.file_key):
                raise AppError(422, "FILE_NOT_UPLOADED", "Файл не завантажено")
        now = self.clock.now()
        sub = SubmissionRow(
            assignment_id=a.id, student_id=student.id,
            attempt_no=self.repo.next_attempt_no(a.id, student.id),
            file_key=data.file_key, file_name=data.file_name or (data.file_key or "").rsplit("/", 1)[-1] or None,
            text=data.text, submitted_at=now, is_late=_assignment_domain(a).is_late(now),
            idempotency_key=idem_key,
        )
        self.db.add(sub)
        try:
            self.db.commit()
        except IntegrityError:  # паралельний запит з тим самим ключем
            self.db.rollback()
            existing = self.repo.by_idempotency_key(student.id, idem_key)
            if existing is None:
                raise
            return self.to_out(existing), False
        return self.to_out(sub), True

    def to_out(self, s: SubmissionRow) -> SubmissionOut:
        g = self.repo.grade_for(s.id)
        student = self.db.get(User, s.student_id)
        status = "GRADED" if g else ("LATE" if s.is_late else "SUBMITTED")
        return SubmissionOut(
            id=s.id, assignment_id=s.assignment_id, student_id=s.student_id,
            student_name=student.full_name if student else None, attempt_no=s.attempt_no,
            file_name=s.file_name, text=s.text, submitted_at=s.submitted_at, is_late=s.is_late, status=status,
            grade=GradeOut(score=g.score, feedback=g.feedback, graded_at=g.graded_at) if g else None,
        )

    def my_submissions(self, user: User, assignment_id: int) -> list[SubmissionOut]:
        a, _ = self._assignment(user, assignment_id, "STUDENT")
        return [self.to_out(s) for s in self.repo.student_submissions(a.id, user.id)]

    def submissions_for_teacher(self, user: User, assignment_id: int) -> list[SubmissionOut]:
        a, _ = self._assignment(user, assignment_id, "TEACHER")
        return [self.to_out(s) for s in self.repo.latest_per_student(a.id)]

    def _submission(self, user: User, submission_id: int) -> tuple[SubmissionRow, AssignmentRow, str]:
        s = self.db.get(SubmissionRow, submission_id)
        if s is None:
            raise not_found("Здачу")
        a = self.repo.assignment(s.assignment_id)
        role = require_course_role(self.access, user, a.course_id)
        if role == "STUDENT" and s.student_id != user.id:
            raise forbidden()
        return s, a, role

    def download_url(self, user: User, submission_id: int) -> str:
        s, _, _ = self._submission(user, submission_id)
        if not s.file_key:
            raise AppError(422, "NO_FILE", "Здача не містить файлу")
        return self.storage.download_url(s.file_key, s.file_name)

    # ---------- оцінювання ----------
    def grade(self, submission_id: int, teacher: User, score: int, feedback: str) -> SubmissionOut:
        s, a, role = self._submission(teacher, submission_id)
        if role not in ("TEACHER", "ADMIN"):
            raise forbidden()
        domain.Grade(score=score, feedback=feedback).validate(a.max_score)
        g = self.repo.grade_for(s.id)
        if g is None:
            g = GradeRow(submission_id=s.id, score=score, feedback=feedback, graded_by=teacher.id,
                         graded_at=self.clock.now())
            self.db.add(g)
        else:
            g.score, g.feedback, g.graded_by, g.graded_at = score, feedback, teacher.id, self.clock.now()
        self.db.commit()
        self.notifier.publish(DomainEvent("submission.graded", {
            "course_id": a.course_id, "assignment_id": a.id, "title": a.title, "student_id": s.student_id,
            "score": score, "max_score": a.max_score,
        }))
        return self.to_out(s)


class QuizService:
    def __init__(self, repo: QuizRepository, access: CourseAccess, clock: Clock):
        self.repo = repo
        self.db = repo.db
        self.access = access
        self.clock = clock

    @staticmethod
    def _domain_quiz(q: QuizRow) -> domain.Quiz:
        return domain.Quiz(id=q.id, time_limit_min=q.time_limit_min, max_attempts=q.max_attempts,
                           opens_at=as_utc(q.opens_at) if q.opens_at else None,
                           closes_at=as_utc(q.closes_at) if q.closes_at else None)

    def _quiz_out(self, q: QuizRow, user: User, role: str) -> QuizOut:
        questions = self.repo.questions(q.id)
        out = QuizOut(id=q.id, course_id=q.course_id, title=q.title, time_limit_min=q.time_limit_min,
                      max_attempts=q.max_attempts, opens_at=q.opens_at, closes_at=q.closes_at,
                      questions_count=len(questions), max_points=sum(x.points for x in questions))
        if role == "STUDENT":
            attempts = [self._settle(a) for a in self.repo.attempts(q.id, user.id)]
            out.attempts_used = len(attempts)
            done = [a.score for a in attempts if a.finished_at]
            out.best_score = max(done) if done else None
            active = [a for a in attempts if a.finished_at is None]
            out.active_attempt_id = active[0].id if active else None
        return out

    def list_quizzes(self, user: User, course_id: int) -> list[QuizOut]:
        role = require_course_role(self.access, user, course_id)
        rows = self.db.scalars(select(QuizRow).where(QuizRow.course_id == course_id).order_by(QuizRow.id))
        return [self._quiz_out(q, user, role) for q in rows]

    def create_quiz(self, user: User, course_id: int, data: QuizIn) -> QuizOut:
        require_course_role(self.access, user, course_id, "TEACHER")
        for i, qi in enumerate(data.questions, 1):
            if qi.type in ("SINGLE", "MULTIPLE"):
                ok = isinstance(qi.correct, list) and qi.correct and all(
                    isinstance(c, int) and 0 <= c < len(qi.options) for c in qi.correct)
                if len(qi.options) < 2 or not ok or (qi.type == "SINGLE" and len(qi.correct) != 1):
                    raise AppError(422, "QUESTION_INVALID", f"Питання {i}: перевірте варіанти і правильну відповідь")
            elif not isinstance(qi.correct, str) or not qi.correct.strip():
                raise AppError(422, "QUESTION_INVALID", f"Питання {i}: вкажіть правильну відповідь")
        q = QuizRow(course_id=course_id, title=data.title, time_limit_min=data.time_limit_min,
                    max_attempts=data.max_attempts, opens_at=data.opens_at, closes_at=data.closes_at)
        self.db.add(q)
        self.db.flush()
        for i, qi in enumerate(data.questions):
            self.db.add(QuestionRow(quiz_id=q.id, position=i, type=qi.type, text=qi.text,
                                    options=qi.options, correct=qi.correct, points=qi.points))
        self.db.commit()
        return self._quiz_out(q, user, "TEACHER")

    def _quiz(self, user: User, quiz_id: int, *roles: str) -> tuple[QuizRow, str]:
        q = self.repo.quiz(quiz_id)
        if q is None:
            raise not_found("Тест")
        return q, require_course_role(self.access, user, q.course_id, *roles)

    def get_quiz(self, user: User, quiz_id: int) -> QuizOut:
        q, role = self._quiz(user, quiz_id)
        return self._quiz_out(q, user, role)

    # ---------- спроби ----------
    def _score(self, attempt: QuizAttemptRow) -> int:
        return sum(a.points for a in self.repo.answers(attempt.id))

    def _settle(self, attempt: QuizAttemptRow) -> QuizAttemptRow:
        """Якщо час вийшов, а спробу не завершено, завершуємо її автоматично."""
        if attempt.finished_at is None:
            d = domain.QuizAttempt(id=attempt.id, started_at=as_utc(attempt.started_at),
                                   deadline_at=as_utc(attempt.deadline_at))
            if d.is_expired(self.clock.now()):
                attempt.finished_at = d.deadline_at
                attempt.score = self._score(attempt)
                self.db.commit()
        return attempt

    def start(self, quiz_id: int, student: User) -> AttemptOut:
        q, _ = self._quiz(student, quiz_id, "STUDENT")
        attempts = [self._settle(a) for a in self.repo.attempts(q.id, student.id)]
        active = [a for a in attempts if a.finished_at is None]
        if active:  # перезавантаження сторінки: продовжуємо ту саму спробу
            return self.attempt_out(active[0])
        now = self.clock.now()
        dq = self._domain_quiz(q)
        if not dq.can_start(len(attempts), now):
            raise AppError(409, "QUIZ_UNAVAILABLE", "Тест закрито або спроби вичерпано")
        a = QuizAttemptRow(quiz_id=q.id, student_id=student.id, started_at=now, deadline_at=dq.deadline_for(now))
        self.db.add(a)
        self.db.commit()
        return self.attempt_out(a)

    def _attempt(self, user: User, attempt_id: int) -> QuizAttemptRow:
        a = self.db.get(QuizAttemptRow, attempt_id)
        if a is None or a.student_id != user.id:
            raise not_found("Спробу")
        return self._settle(a)

    def attempt_out(self, a: QuizAttemptRow) -> AttemptOut:
        q = self.repo.quiz(a.quiz_id)
        questions = self.repo.questions(a.quiz_id)
        left = int((as_utc(a.deadline_at) - self.clock.now()).total_seconds())
        return AttemptOut(
            id=a.id, quiz_id=a.quiz_id, quiz_title=q.title, started_at=a.started_at, deadline_at=a.deadline_at,
            finished_at=a.finished_at, seconds_left=max(0, left) if a.finished_at is None else 0,
            score=a.score if a.finished_at else None, max_points=sum(x.points for x in questions),
            questions=[QuestionOut(id=x.id, type=x.type, text=x.text, options=list(x.options or []),
                                   points=x.points) for x in questions],
            answers={x.question_id: x.value for x in self.repo.answers(a.id)},
        )

    def get_attempt(self, user: User, attempt_id: int) -> AttemptOut:
        return self.attempt_out(self._attempt(user, attempt_id))

    def save_answer(self, attempt_id: int, question_id: int, value, user: User) -> None:
        a = self._attempt(user, attempt_id)
        if a.finished_at is not None:
            raise AppError(409, "QUIZ_TIME_OVER", "Час тесту вичерпано або спробу завершено")
        q = self.db.get(QuestionRow, question_id)
        if q is None or q.quiz_id != a.quiz_id:
            raise not_found("Питання")
        points = to_domain_question(q).check(value)
        ans = self.repo.answer(a.id, q.id)
        if ans is None:
            self.db.add(AnswerRow(attempt_id=a.id, question_id=q.id, value=value, points=points))
        else:
            ans.value, ans.points = value, points
        self.db.commit()

    def finish(self, attempt_id: int, user: User) -> AttemptOut:
        a = self.db.get(QuizAttemptRow, attempt_id)
        if a is None or a.student_id != user.id:
            raise not_found("Спробу")
        d = domain.QuizAttempt(id=a.id, started_at=as_utc(a.started_at), deadline_at=as_utc(a.deadline_at),
                               finished_at=a.finished_at)
        d.finish(self.clock.now())
        a.finished_at = d.finished_at
        a.score = self._score(a)
        self.db.commit()
        return self.attempt_out(a)


class GradebookService:
    def __init__(self, db: Session, access: CourseAccess):
        self.db = db
        self.access = access

    def build(self, user: User, course_id: int) -> Gradebook:
        role = require_course_role(self.access, user, course_id)
        assignments = list(self.db.scalars(select(AssignmentRow).where(AssignmentRow.course_id == course_id)
                                           .order_by(AssignmentRow.due_at)))
        quizzes = list(self.db.scalars(select(QuizRow).where(QuizRow.course_id == course_id).order_by(QuizRow.id)))
        columns = [{"key": f"a{a.id}", "title": a.title, "max": a.max_score} for a in assignments]
        qrepo = QuizRepository(self.db)
        for q in quizzes:
            columns.append({"key": f"q{q.id}", "title": q.title,
                            "max": sum(x.points for x in qrepo.questions(q.id))})
        student_ids = [user.id] if role == "STUDENT" else self.access.student_ids(course_id)
        rows = []
        srepo = SubmissionRepository(self.db)
        for sid in student_ids:
            st = self.db.get(User, sid)
            scores: dict[str, int | None] = {}
            for a in assignments:
                subs = srepo.student_submissions(a.id, sid)
                g = srepo.grade_for(subs[0].id) if subs else None
                scores[f"a{a.id}"] = g.score if g else None
            for q in quizzes:
                done = [x.score for x in qrepo.attempts(q.id, sid) if x.finished_at]
                scores[f"q{q.id}"] = max(done) if done else None
            rows.append(GradebookRow(student_id=sid, student_name=st.full_name, scores=scores,
                                     total=sum(v for v in scores.values() if v)))
        rows.sort(key=lambda r: r.student_name)
        return Gradebook(columns=columns, rows=rows)

    @staticmethod
    def to_csv(gb: Gradebook) -> str:
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(["Студент"] + [f"{c['title']} (з {c['max']})" for c in gb.columns] + ["Разом"])
        for r in gb.rows:
            w.writerow([r.student_name] + ["" if r.scores[c["key"]] is None else r.scores[c["key"]]
                                           for c in gb.columns] + [r.total])
        return "﻿" + buf.getvalue()
