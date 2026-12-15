from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginIn(BaseModel):
    email: str
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class TokensOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str
    group_id: int | None
    group_name: str | None = None
    is_active: bool


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=8)
    role: str = Field(pattern="^(ADMIN|TEACHER|STUDENT)$")
    group_id: int | None = None


class UserPatch(BaseModel):
    full_name: str | None = None
    is_active: bool | None = None
    group_id: int | None = None


class GroupIn(BaseModel):
    name: str = Field(min_length=2, max_length=50)


class GroupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    students: int = 0
