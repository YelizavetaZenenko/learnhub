from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.auth import service
from app.modules.auth.deps import current_user, require_roles
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    GroupIn,
    GroupOut,
    LoginIn,
    RefreshIn,
    TokensOut,
    UserCreate,
    UserOut,
    UserPatch,
)

router = APIRouter(tags=["auth"])
admin_only = require_roles("ADMIN")


@router.post("/auth/login", response_model=TokensOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    return service.login(db, body.email, body.password)


@router.post("/auth/refresh", response_model=TokensOut)
def refresh(body: RefreshIn, db: Session = Depends(get_db)):
    return service.refresh(db, body.refresh_token)


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return service.to_out(user)


@router.get("/users", response_model=list[UserOut])
def list_users(role: str | None = None, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    q = select(User).order_by(User.role, User.full_name)
    if role:
        q = q.where(User.role == role)
    return [service.to_out(u) for u in db.scalars(q)]


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(body: UserCreate, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return service.to_out(service.create_user(db, body))


@router.patch("/users/{user_id}", response_model=UserOut)
def patch_user(user_id: int, body: UserPatch, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return service.to_out(service.patch_user(db, user_id, body))


@router.get("/groups", response_model=list[GroupOut])
def list_groups(db: Session = Depends(get_db), _: User = Depends(require_roles("ADMIN", "TEACHER"))):
    return service.list_groups(db)


@router.post("/groups", response_model=GroupOut, status_code=201)
def create_group(body: GroupIn, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    g = service.create_group(db, body.name)
    return GroupOut(id=g.id, name=g.name)
