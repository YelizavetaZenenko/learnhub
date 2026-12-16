"""Журнал дій: middleware записує всі змінювальні запити до API."""
import logging

from fastapi import FastAPI, Request

from app.core.db import SessionLocal
from app.core.security import decode_token
from app.modules.communication.models import AuditLog

log = logging.getLogger("learnhub.audit")
MUTATING = {"POST", "PUT", "PATCH", "DELETE"}


def install_audit(app: FastAPI) -> None:
    @app.middleware("http")
    async def audit(request: Request, call_next):
        response = await call_next(request)
        if request.method in MUTATING and request.url.path.startswith("/api/v1"):
            route = request.scope.get("route")
            path = getattr(route, "path", request.url.path)
            if not path.startswith("/api/v1"):
                path = "/api/v1" + path
            auth = request.headers.get("authorization", "")
            data = decode_token(auth[7:], "access") if auth.lower().startswith("bearer ") else None
            try:
                with SessionLocal() as db:
                    db.add(AuditLog(
                        user_id=int(data["sub"]) if data else None, action=f"{request.method} {path}",
                        status=response.status_code, ip=request.client.host if request.client else None,
                        details={"path": request.url.path},
                    ))
                    db.commit()
            except Exception:
                log.exception("audit write failed")
        return response
