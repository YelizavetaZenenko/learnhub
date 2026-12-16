from datetime import timedelta

import pytest

from app.modules.assessments.models import AssignmentRow
from tests.conftest import NOW


@pytest.fixture
def assignment(db, course):
    a = AssignmentRow(course_id=course.id, title="Лабораторна робота 1", description="",
                      due_at=NOW + timedelta(hours=20), max_score=10)
    db.add(a)
    db.commit()
    return a
