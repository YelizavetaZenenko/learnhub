from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.db import get_db
from app.core.events import NotificationPublisher, get_publisher
from app.modules.auth.interfaces import User, current_user, require_roles
from app.modules.communication.schemas import (
    Analytics,
    AnnouncementIn,
    AnnouncementOut,
    AuditOut,
    CalendarItem,
    CommentIn,
    CommentOut,
    NotificationList,
    PrefsIn,
    PrefsOut,
    RemindIn,
)
from app.modules.communication.service import CommunicationService

router = APIRouter(tags=["communication"])


def svc(db: Session = Depends(get_db), publisher: NotificationPublisher = Depends(get_publisher),
        clock: Clock = Depends(get_clock)) -> CommunicationService:
    return CommunicationService(db, publisher, clock)


@router.get("/courses/{course_id}/announcements", response_model=list[AnnouncementOut])
def announcements(course_id: int, s: CommunicationService = Depends(svc), user: User = Depends(current_user)):
    return s.announcements(user, course_id)


@router.post("/courses/{course_id}/announcements", response_model=AnnouncementOut, status_code=201)
def announce(course_id: int, body: AnnouncementIn, s: CommunicationService = Depends(svc),
             user: User = Depends(current_user)):
    return s.announce(user, course_id, body.title, body.body)


@router.get("/assignments/{assignment_id}/comments", response_model=list[CommentOut])
def comments(assignment_id: int, s: CommunicationService = Depends(svc), user: User = Depends(current_user)):
    return s.comments(user, assignment_id)


@router.post("/assignments/{assignment_id}/comments", response_model=CommentOut, status_code=201)
def add_comment(assignment_id: int, body: CommentIn, s: CommunicationService = Depends(svc),
                user: User = Depends(current_user)):
    return s.add_comment(user, assignment_id, body.body)


@router.get("/notifications", response_model=NotificationList)
def notifications(s: CommunicationService = Depends(svc), user: User = Depends(current_user)):
    return s.notifications(user)


@router.post("/notifications/{notification_id}/read", status_code=204)
def mark_read(notification_id: int, s: CommunicationService = Depends(svc), user: User = Depends(current_user)):
    s.mark_read(user, notification_id)
    return Response(status_code=204)


@router.post("/notifications/read-all", status_code=204)
def mark_all_read(s: CommunicationService = Depends(svc), user: User = Depends(current_user)):
    s.mark_read(user, None)
    return Response(status_code=204)


@router.get("/notifications/settings", response_model=PrefsOut)
def get_prefs(s: CommunicationService = Depends(svc), user: User = Depends(current_user)):
    return PrefsOut(email_types=s.prefs(user))


@router.put("/notifications/settings", response_model=PrefsOut)
def set_prefs(body: PrefsIn, s: CommunicationService = Depends(svc), user: User = Depends(current_user)):
    return PrefsOut(email_types=s.set_prefs(user, body.email_types))


@router.get("/calendar", response_model=list[CalendarItem])
def calendar(s: CommunicationService = Depends(svc), user: User = Depends(current_user)):
    return s.calendar(user)


@router.get("/courses/{course_id}/analytics", response_model=Analytics)
def analytics(course_id: int, s: CommunicationService = Depends(svc), user: User = Depends(current_user)):
    return s.analytics(user, course_id)


@router.post("/courses/{course_id}/analytics/remind")
def remind(course_id: int, body: RemindIn, s: CommunicationService = Depends(svc),
           user: User = Depends(current_user)):
    return {"sent": s.remind(user, course_id, body.user_ids, body.message)}


@router.get("/audit", response_model=list[AuditOut])
def audit(limit: int = Query(200, le=1000), user_id: int | None = None, s: CommunicationService = Depends(svc),
          _: User = Depends(require_roles("ADMIN"))):
    return s.audit(limit, user_id)
