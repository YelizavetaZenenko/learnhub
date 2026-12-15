from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.db import get_db
from app.core.events import NotificationPublisher, get_publisher
from app.infrastructure.storage import FileStorage, get_storage
from app.modules.auth.interfaces import User, current_user, require_roles
from app.modules.courses.schemas import (
    CourseDetail,
    CourseIn,
    CourseOut,
    EnrollIn,
    EnrollOut,
    MaterialIn,
    MaterialOut,
    MemberOut,
    SectionIn,
    SectionOut,
    SectionPatch,
    UploadIn,
    UploadOut,
)
from app.modules.courses.service import CourseService

router = APIRouter(tags=["courses"])


def svc(
    db: Session = Depends(get_db),
    storage: FileStorage = Depends(get_storage),
    publisher: NotificationPublisher = Depends(get_publisher),
    clock: Clock = Depends(get_clock),
) -> CourseService:
    return CourseService(db, storage, publisher, clock)


@router.get("/courses", response_model=list[CourseOut])
def my_courses(s: CourseService = Depends(svc), user: User = Depends(current_user)):
    return s.my_courses(user)


@router.post("/courses", response_model=CourseOut, status_code=201)
def create_course(body: CourseIn, s: CourseService = Depends(svc), _: User = Depends(require_roles("ADMIN"))):
    return s.create_course(body)


@router.get("/courses/{course_id}", response_model=CourseDetail)
def get_course(course_id: int, s: CourseService = Depends(svc), user: User = Depends(current_user)):
    return s.get_course(user, course_id)


@router.post("/courses/{course_id}/enrollments", response_model=EnrollOut)
def enroll(course_id: int, body: EnrollIn, s: CourseService = Depends(svc), user: User = Depends(current_user)):
    return s.enroll(user, course_id, body)


@router.get("/courses/{course_id}/members", response_model=list[MemberOut])
def members(course_id: int, s: CourseService = Depends(svc), user: User = Depends(current_user)):
    return s.members(user, course_id)


@router.post("/courses/{course_id}/sections", response_model=SectionOut, status_code=201)
def add_section(course_id: int, body: SectionIn, s: CourseService = Depends(svc),
                user: User = Depends(current_user)):
    sec = s.add_section(user, course_id, body.title, body.position)
    return SectionOut(id=sec.id, title=sec.title, position=sec.position, materials=[])


@router.patch("/sections/{section_id}", response_model=SectionOut)
def patch_section(section_id: int, body: SectionPatch, s: CourseService = Depends(svc),
                  user: User = Depends(current_user)):
    sec = s.patch_section(user, section_id, body.title, body.position)
    return SectionOut(id=sec.id, title=sec.title, position=sec.position, materials=[])


@router.post("/sections/{section_id}/materials/upload-url", response_model=UploadOut)
def material_upload_url(section_id: int, body: UploadIn, s: CourseService = Depends(svc),
                        user: User = Depends(current_user)):
    return s.material_upload_url(user, section_id, body)


@router.post("/sections/{section_id}/materials", response_model=MaterialOut, status_code=201)
def add_material(section_id: int, body: MaterialIn, s: CourseService = Depends(svc),
                 user: User = Depends(current_user)):
    return s.add_material(user, section_id, body)


@router.get("/materials/{material_id}/download")
def material_download(material_id: int, s: CourseService = Depends(svc), user: User = Depends(current_user)):
    return {"url": s.material_download(user, material_id)}


@router.delete("/materials/{material_id}", status_code=204)
def delete_material(material_id: int, s: CourseService = Depends(svc), user: User = Depends(current_user)):
    s.delete_material(user, material_id)
    return Response(status_code=204)
