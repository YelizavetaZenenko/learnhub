from datetime import UTC, datetime, timedelta

from app.modules.assessments.models import (
    AssignmentRow,
    GradeRow,
    QuestionRow,
    QuizAttemptRow,
    QuizRow,
    SubmissionRow,
)


def seed(db, ctx: dict) -> None:
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    course, teacher, students = ctx["course"], ctx["teacher"], ctx["students"]
    intro = AssignmentRow(course_id=course.id, title="Вступне завдання",
                          description="Опишіть предметну область вашої системи (1–2 сторінки).",
                          due_at=now - timedelta(days=3), max_score=5)
    lab1 = AssignmentRow(course_id=course.id, title="Лабораторна робота 1",
                         description="Побудуйте контекстну діаграму C4 і опишіть зовнішні системи. "
                                     "Здайте звіт у форматі PDF.",
                         due_at=now + timedelta(days=7), max_score=10)
    lab2 = AssignmentRow(course_id=course.id, title="Лабораторна робота 2",
                         description="Оберіть архітектурний стиль і оформіть рішення у вигляді ADR.",
                         due_at=now + timedelta(days=14), max_score=10)
    db.add_all([intro, lab1, lab2])
    db.flush()
    # частина студентів здала вступне завдання, частина з оцінками
    for i, s in enumerate(students[:7]):
        sub = SubmissionRow(assignment_id=intro.id, student_id=s.id, attempt_no=1, file_key=None,
                            text="Предметна область: облік заявок у сервісному центрі.",
                            submitted_at=now - timedelta(days=4, hours=i), is_late=i == 6,
                            idempotency_key=f"seed-{s.id}")
        db.add(sub)
        db.flush()
        if i < 5:
            db.add(GradeRow(submission_id=sub.id, score=[5, 4, 5, 3, 4][i], feedback="Добре",
                            graded_by=teacher.id, graded_at=now - timedelta(days=2)))
    quiz = QuizRow(course_id=course.id, title="Тест: архітектурні стилі", time_limit_min=10, max_attempts=2,
                   opens_at=now - timedelta(days=1), closes_at=now + timedelta(days=7))
    db.add(quiz)
    db.flush()
    db.add_all([
        QuestionRow(quiz_id=quiz.id, position=0, type="SINGLE", text="Який стиль обрано для LearnHub?",
                    options=["Мікросервіси", "Модульний моноліт", "Безсерверна архітектура"], correct=[1], points=1),
        QuestionRow(quiz_id=quiz.id, position=1, type="MULTIPLE",
                    text="Які з елементів є контейнерами в моделі C4?",
                    options=["Веб-застосунок", "База даних", "Клас Python", "Черга повідомлень"],
                    correct=[0, 1, 3], points=2),
        QuestionRow(quiz_id=quiz.id, position=2, type="SHORT",
                    text="Як називається документ, що фіксує архітектурне рішення? (абревіатура)",
                    options=[], correct="ADR", points=1),
    ])
    for i, s in enumerate(students[1:4]):
        db.add(QuizAttemptRow(quiz_id=quiz.id, student_id=s.id, started_at=now - timedelta(hours=5 + i),
                              deadline_at=now - timedelta(hours=5 + i) + timedelta(minutes=10),
                              finished_at=now - timedelta(hours=5 + i) + timedelta(minutes=7), score=[4, 3, 2][i]))
    ctx.update(lab1=lab1, intro=intro)
