"""Імпортує моделі всіх встановлених модулів (для Alembic і тестів)."""
import importlib
import pkgutil

import app.modules as modules_pkg
from app.core.db import Base


def load_all_models() -> type[Base]:
    for m in pkgutil.iter_modules(modules_pkg.__path__):
        try:
            importlib.import_module(f"app.modules.{m.name}.models")
        except ModuleNotFoundError as e:
            if e.name != f"app.modules.{m.name}.models":
                raise
    return Base
