from datetime import UTC, datetime, timedelta

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.errors import AppError, forbidden
from app.core.security import decode_token
from app.modules.auth.models import User

bearer = HTTPBearer(auto_error=False)


def current_user(
    cred: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)
) -> User:
    if cred is None:
        raise AppError(401, "UNAUTHORIZED", "Потрібна автентифікація")
    data = decode_token(cred.credentials, "access")
    if data is None:
        raise AppError(401, "TOKEN_INVALID", "Токен недійсний або прострочений")
    user = db.get(User, int(data["sub"]))
    if user is None or not user.is_active:
        raise AppError(401, "USER_BLOCKED", "Обліковий запис заблоковано")
    now = datetime.now(UTC)
    seen = user.last_seen_at
    if seen is None or (seen if seen.tzinfo else seen.replace(tzinfo=UTC)) < now - timedelta(minutes=5):
        user.last_seen_at = now
        db.commit()
    return user


def require_roles(*roles: str):
    def checker(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise forbidden()
        return user

    return checker
