"""Підключення модуля communication до застосунку."""
from fastapi import FastAPI

from app.modules.communication.audit import install_audit
from app.modules.communication.publisher import RqNotificationPublisher


def setup(app: FastAPI) -> None:
    if getattr(app.state, "publisher", None) is None:
        app.state.publisher = RqNotificationPublisher()
    install_audit(app)
