from datetime import timedelta

import pytest

from app.modules.assessments.models import AssignmentRow, QuestionRow, QuizRow
from tests.conftest import NOW


@pytest.fixture
def assignment(db, course):
    a = AssignmentRow(course_id=course.id, title="Лабораторна робота 1", description="",
                      due_at=NOW + timedelta(days=5), max_score=10)
    db.add(a)
    db.commit()
    return a


@pytest.fixture
def quiz(db, course):
    q = QuizRow(course_id=course.id, title="Тест 1", time_limit_min=10, max_attempts=2,
                opens_at=NOW - timedelta(days=1), closes_at=NOW + timedelta(days=1))
    db.add(q)
    db.flush()
    db.add_all([
        QuestionRow(quiz_id=q.id, position=0, type="SINGLE", text="2+2?", options=["3", "4"], correct=[1], points=1),
        QuestionRow(quiz_id=q.id, position=1, type="SHORT", text="Абревіатура?", options=[], correct="ADR",
                    points=2),
    ])
    db.commit()
    return q
