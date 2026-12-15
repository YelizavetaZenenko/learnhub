"""Модульні тести правил оцінювання: TC-05, TC-07, TC-08, TC-09 (Михайло)."""
from datetime import datetime, timedelta, timezone

import pytest

from app.core.errors import AppError
from app.modules.assessments.domain import Assignment, Grade, Question, QuestionType, Quiz, QuizAttempt

DUE = datetime(2026, 12, 20, 23, 59, tzinfo=timezone.utc)


def test_submission_before_deadline_is_not_late():
    a = Assignment(id=1, course_id=1, title="ЛР1",
                   due_at=DUE, max_score=10)
    assert a.is_late(DUE - timedelta(seconds=1)) is False


def test_submission_after_deadline_is_late():
    a = Assignment(id=1, course_id=1, title="ЛР1",
                   due_at=DUE, max_score=10)
    assert a.is_late(DUE + timedelta(seconds=1)) is True


def test_grade_above_max_rejected():
    with pytest.raises(AppError) as e:
        Grade(score=11).validate(max_score=10)
    assert e.value.status == 422


def test_grade_within_range_ok():
    Grade(score=10).validate(max_score=10)


def test_attempt_expires_at_server_deadline():
    start = DUE - timedelta(hours=1)
    quiz = Quiz(id=1, time_limit_min=20, max_attempts=1)
    att = QuizAttempt(id=1, started_at=start, deadline_at=quiz.deadline_for(start))
    assert att.is_expired(start + timedelta(minutes=19, seconds=59)) is False
    assert att.is_expired(start + timedelta(minutes=20)) is True


def test_deadline_not_after_quiz_close():
    close = DUE
    quiz = Quiz(id=1, time_limit_min=30, max_attempts=1, closes_at=close)
    assert quiz.deadline_for(close - timedelta(minutes=10)) == close


def test_finish_twice_rejected():
    att = QuizAttempt(id=1, started_at=DUE, deadline_at=DUE + timedelta(minutes=10))
    att.finish(DUE + timedelta(minutes=5))
    with pytest.raises(AppError):
        att.finish(DUE + timedelta(minutes=6))


def test_can_start_respects_attempts_and_dates():
    quiz = Quiz(id=1, time_limit_min=10, max_attempts=2, opens_at=DUE, closes_at=DUE + timedelta(days=1))
    assert quiz.can_start(0, DUE - timedelta(minutes=1)) is False
    assert quiz.can_start(1, DUE + timedelta(hours=1)) is True
    assert quiz.can_start(2, DUE + timedelta(hours=1)) is False


@pytest.mark.parametrize("qtype,correct,value,points", [
    (QuestionType.SINGLE, [1], 1, 2),
    (QuestionType.SINGLE, [1], 0, 0),
    (QuestionType.MULTIPLE, [0, 2], [2, 0], 2),
    (QuestionType.MULTIPLE, [0, 2], [0], 0),
    (QuestionType.SHORT, "ADR", " adr ", 2),
    (QuestionType.SHORT, "ADR", "UML", 0),
    (QuestionType.SINGLE, [1], None, 0),
])
def test_question_check_all_types(qtype, correct, value, points):
    q = Question(id=1, type=qtype, options=["a", "b", "c"], correct=correct, points=2)
    assert q.check(value) == points
