from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError, not_found
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.modules.auth.models import StudentGroup, User
from app.modules.auth.schemas import TokensOut, UserCreate, UserOut, UserPatch


def _tokens(user: User) -> TokensOut:
    return TokensOut(
        access_token=create_token(user.id, user.role, "access"),
        refresh_token=create_token(user.id, user.role, "refresh"),
    )


def login(db: Session, email: str, password: str) -> TokensOut:
    user = db.scalar(select(User).where(User.email == email.lower().strip()))
    if user is None or not verify_password(password, user.password_hash):
        raise AppError(401, "INVALID_CREDENTIALS", "Неправильна пошта або пароль")
    if not user.is_active:
        raise AppError(401, "USER_BLOCKED", "Обліковий запис заблоковано")
    return _tokens(user)


def refresh(db: Session, token: str) -> TokensOut:
    data = decode_token(token, "refresh")
    user = db.get(User, int(data["sub"])) if data else None
    if user is None or not user.is_active:
        raise AppError(401, "TOKEN_INVALID", "Токен оновлення недійсний")
    return _tokens(user)


def to_out(user: User) -> UserOut:
    out = UserOut.model_validate(user)
    out.group_name = user.group.name if user.group else None
    return out


def create_user(db: Session, data: UserCreate) -> User:
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise AppError(409, "EMAIL_TAKEN", "Користувач з такою поштою вже існує")
    if data.group_id is not None and db.get(StudentGroup, data.group_id) is None:
        raise not_found("Групу")
    user = User(
        email=email, full_name=data.full_name, password_hash=hash_password(data.password),
        role=data.role, group_id=data.group_id,
    )
    db.add(user)
    db.commit()
    return user


def patch_user(db: Session, user_id: int, data: UserPatch) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise not_found("Користувача")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(user, k, v)
    db.commit()
    return user


def list_groups(db: Session) -> list[dict]:
    rows = db.execute(
        select(StudentGroup, func.count(User.id))
        .outerjoin(User, User.group_id == StudentGroup.id)
        .group_by(StudentGroup.id)
        .order_by(StudentGroup.name)
    ).all()
    return [{"id": g.id, "name": g.name, "students": n} for g, n in rows]


def create_group(db: Session, name: str) -> StudentGroup:
    if db.scalar(select(StudentGroup).where(StudentGroup.name == name)):
        raise AppError(409, "GROUP_EXISTS", "Група з такою назвою вже існує")
    g = StudentGroup(name=name)
    db.add(g)
    db.commit()
    return g
