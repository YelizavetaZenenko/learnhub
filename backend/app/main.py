"""Точка входу API.

Модулі підключаються автоматично: кожен пакет у app/modules може мати
router.py (змінна router) і module.py (функція setup(app)).
Тому новий модуль не потребує змін у цьому файлі.
"""
import importlib
import pkgutil

from fastapi import FastAPI

import app.modules as modules_pkg
from app.core.config import get_settings
from app.core.errors import install_error_handlers
from app.core.health import router as health_router


def installed_modules() -> list[str]:
    return sorted(m.name for m in pkgutil.iter_modules(modules_pkg.__path__) if m.ispkg)


def _try_import(name: str):
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as e:
        if e.name == name:
            return None
        raise


def create_app() -> FastAPI:
    app = FastAPI(
        title=get_settings().app_name,
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        description="API платформи дистанційного навчання LearnHub",
    )
    install_error_handlers(app)
    app.include_router(health_router)
    for name in installed_modules():
        router_mod = _try_import(f"app.modules.{name}.router")
        if router_mod is not None:
            app.include_router(router_mod.router, prefix="/api/v1")
        setup_mod = _try_import(f"app.modules.{name}.module")
        if setup_mod is not None:
            setup_mod.setup(app)
    return app


app = create_app()
