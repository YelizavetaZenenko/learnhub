from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CourseIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = ""
    teacher_id: int | None = None


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    my_role: str | None = None
    teachers: list[str] = []
    students: int = 0


class EnrollIn(BaseModel):
    user_id: int | None = None
    group_id: int | None = None
    role: str = Field(default="STUDENT", pattern="^(TEACHER|STUDENT)$")

    @model_validator(mode="after")
    def one_target(self):
        if (self.user_id is None) == (self.group_id is None):
            raise ValueError("вкажіть user_id або group_id")
        return self


class EnrollOut(BaseModel):
    added: int
    skipped: int


class MemberOut(BaseModel):
    user_id: int
    full_name: str
    email: str
    role: str
    group_name: str | None


class SectionIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    position: int | None = None


class SectionPatch(BaseModel):
    title: str | None = None
    position: int | None = None


class UploadIn(BaseModel):
    file_name: str = Field(min_length=1, max_length=255)
    size: int = Field(gt=0)
    content_type: str = "application/octet-stream"


class UploadOut(BaseModel):
    url: str
    file_key: str


class MaterialIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    kind: str = Field(pattern="^(TEXT|LINK|FILE)$")
    body: str | None = None
    url: str | None = None
    file_key: str | None = None
    file_name: str | None = None
    visible_from: datetime | None = None


class MaterialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    kind: str
    body: str | None
    url: str | None
    file_name: str | None
    visible_from: datetime | None
    is_visible: bool = True


class SectionOut(BaseModel):
    id: int
    title: str
    position: int
    materials: list[MaterialOut]


class CourseDetail(CourseOut):
    sections: list[SectionOut] = []
