"""Демонстраційні дані: python -m app.seed

Створює користувачів, групу і курс. Модулі можуть додати свої дані у файлі seed.py (функція seed(db, ctx)).
Пароль усіх демо-користувачів: password123
"""
import importlib
import pkgutil

from sqlalchemy import select

import app.modules as modules_pkg
from app.core.db import SessionLocal
from app.core.security import hash_password

PASSWORD = "password123"
ORDER = ["auth", "courses", "assessments", "communication"]


def main() -> None:
    from app.modules.auth.models import User

    names = [m.name for m in pkgutil.iter_modules(modules_pkg.__path__)]
    names.sort(key=lambda n: ORDER.index(n) if n in ORDER else 99)
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == "admin@test.ua")):
            print("Демо-дані вже є, пропускаю")
            return
        ctx: dict = {"password_hash": hash_password(PASSWORD)}
        for name in names:
            try:
                mod = importlib.import_module(f"app.modules.{name}.seed")
            except ModuleNotFoundError:
                continue
            mod.seed(db, ctx)
            db.commit()
            print(f"seed: {name}")
    print("Готово. Вхід: admin@test.ua / teacher@test.ua / student@test.ua, пароль", PASSWORD)


if __name__ == "__main__":
    main()
