from app.modules.courses.models import Course, Enrollment, Material, Section


def seed(db, ctx: dict) -> None:
    course = Course(title="Архітектура ПЗ",
                    description="Архітектурні стилі, моделювання C4, ADR, якість і розгортання програмних систем.")
    course2 = Course(title="Бази даних", description="Реляційна модель, SQL, нормалізація, транзакції.")
    db.add_all([course, course2])
    db.flush()
    db.add(Enrollment(course_id=course.id, user_id=ctx["teacher"].id, role="TEACHER"))
    db.add(Enrollment(course_id=course2.id, user_id=ctx["teacher"].id, role="TEACHER"))
    for s in ctx["students"]:
        db.add(Enrollment(course_id=course.id, user_id=s.id, role="STUDENT"))
    for s in ctx["students"][:5]:
        db.add(Enrollment(course_id=course2.id, user_id=s.id, role="STUDENT"))
    weeks: list[tuple[str, list[tuple[str, str, str | None, str | None]]]] = [
        ("Тиждень 1. Вступ до архітектури", [
            ("Що таке архітектура ПЗ", "TEXT", "Архітектура — це набір найважливіших рішень про будову системи, "
             "які дорого змінювати пізніше.", None),
            ("Модель C4: офіційний сайт", "LINK", None, "https://c4model.com"),
        ]),
        ("Тиждень 2. Архітектурні стилі", [
            ("Моноліт, модульний моноліт, мікросервіси", "TEXT",
             "Порівняння стилів за складністю, масштабованістю і вартістю підтримки.", None),
        ]),
        ("Тиждень 3. Рішення та їх документування", [
            ("Шаблон ADR", "LINK", None, "https://adr.github.io"),
        ]),
    ]
    for pos, (title, mats) in enumerate(weeks, 1):
        sec = Section(course_id=course.id, title=title, position=pos)
        db.add(sec)
        db.flush()
        for t, kind, body, url in mats:
            db.add(Material(section_id=sec.id, title=t, kind=kind, body=body, url=url))
    ctx.update(course=course, course2=course2)
