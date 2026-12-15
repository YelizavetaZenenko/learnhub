from app.modules.auth.models import StudentGroup, User

STUDENTS = [
    "Ігор Мельник", "Анна Бондар", "Дмитро Савчук", "Катерина Литвин", "Максим Ткаченко",
    "Олена Шевчук", "Павло Кравець", "Софія Гнатюк", "Тарас Олійник", "Юлія Марченко",
]


def seed(db, ctx: dict) -> None:
    pw = ctx["password_hash"]
    g1, g2 = StudentGroup(name="ПЗ-31"), StudentGroup(name="ПЗ-32")
    db.add_all([g1, g2])
    db.flush()
    admin = User(email="admin@test.ua", full_name="Адміністратор платформи", password_hash=pw, role="ADMIN")
    teacher = User(email="teacher@test.ua", full_name="Олена Коваль", password_hash=pw, role="TEACHER")
    teacher2 = User(email="teacher2@test.ua", full_name="Андрій Руденко", password_hash=pw, role="TEACHER")
    students = []
    for i, name in enumerate(STUDENTS):
        email = "student@test.ua" if i == 0 else f"student{i + 1}@test.ua"
        students.append(User(email=email, full_name=name, password_hash=pw, role="STUDENT", group_id=g1.id))
    other = [User(email=f"s32-{i}@test.ua", full_name=n, password_hash=pw, role="STUDENT", group_id=g2.id)
             for i, n in enumerate(["Віктор Зайченко", "Наталія Пономар", "Роман Левченко"], 1)]
    db.add_all([admin, teacher, teacher2, *students, *other])
    db.flush()
    ctx.update(admin=admin, teacher=teacher, students=students, group=g1)
