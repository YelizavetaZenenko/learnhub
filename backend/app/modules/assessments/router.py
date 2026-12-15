from fastapi import APIRouter, Depends, Header, Request, Response
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.db import get_db
from app.core.errors import AppError
from app.core.events import NotificationPublisher, get_publisher
from app.infrastructure.storage import FileStorage, get_storage
from app.modules.assessments.repository import QuizRepository, SubmissionRepository
from app.modules.assessments.schemas import (
    AnswerIn,
    AssignmentIn,
    AssignmentOut,
    AttemptOut,
    Gradebook,
    GradeIn,
    QuizIn,
    QuizOut,
    SubmissionIn,
    SubmissionOut,
    UploadIn,
    UploadOut,
)
from app.modules.assessments.service import GradebookService, QuizService, SubmissionService
from app.modules.auth.interfaces import User, current_user
from app.modules.courses.interfaces import SqlCourseAccess

router = APIRouter(tags=["assessments"])


def submissions(db: Session = Depends(get_db), storage: FileStorage = Depends(get_storage),
                publisher: NotificationPublisher = Depends(get_publisher),
                clock: Clock = Depends(get_clock)) -> SubmissionService:
    return SubmissionService(SubmissionRepository(db), SqlCourseAccess(db), storage, publisher, clock)


def quizzes(db: Session = Depends(get_db), clock: Clock = Depends(get_clock)) -> QuizService:
    return QuizService(QuizRepository(db), SqlCourseAccess(db), clock)


# ---------- завдання ----------
@router.get("/courses/{course_id}/assignments", response_model=list[AssignmentOut])
def list_assignments(course_id: int, s: SubmissionService = Depends(submissions),
                     user: User = Depends(current_user)):
    return s.list_assignments(user, course_id)


@router.post("/courses/{course_id}/assignments", response_model=AssignmentOut, status_code=201)
def create_assignment(course_id: int, body: AssignmentIn, s: SubmissionService = Depends(submissions),
                      user: User = Depends(current_user)):
    return s.create_assignment(user, course_id, body)


@router.get("/assignments/{assignment_id}", response_model=AssignmentOut)
def get_assignment(assignment_id: int, s: SubmissionService = Depends(submissions),
                   user: User = Depends(current_user)):
    return s.get_assignment(user, assignment_id)


@router.post("/assignments/{assignment_id}/upload-url", response_model=UploadOut)
def upload_url(assignment_id: int, body: UploadIn, s: SubmissionService = Depends(submissions),
               user: User = Depends(current_user)):
    return s.upload_url(user, assignment_id, body)


@router.post("/assignments/{assignment_id}/submissions", response_model=SubmissionOut, status_code=201)
def submit(assignment_id: int, body: SubmissionIn, response: Response,
           idempotency_key: str = Header(..., alias="Idempotency-Key", min_length=1, max_length=100),
           s: SubmissionService = Depends(submissions), user: User = Depends(current_user)):
    out, created = s.submit(assignment_id, user, body, idempotency_key)
    if not created:
        response.status_code = 200
    return out


@router.get("/assignments/{assignment_id}/submissions", response_model=list[SubmissionOut])
def list_submissions(assignment_id: int, s: SubmissionService = Depends(submissions),
                     user: User = Depends(current_user)):
    if user.role == "STUDENT":
        return s.my_submissions(user, assignment_id)
    return s.submissions_for_teacher(user, assignment_id)


@router.get("/submissions/{submission_id}/download")
def download(submission_id: int, s: SubmissionService = Depends(submissions), user: User = Depends(current_user)):
    return {"url": s.download_url(user, submission_id)}


@router.put("/submissions/{submission_id}/grade", response_model=SubmissionOut)
def grade(submission_id: int, body: GradeIn, s: SubmissionService = Depends(submissions),
          user: User = Depends(current_user)):
    return s.grade(submission_id, user, body.score, body.feedback)


# ---------- тести ----------
@router.get("/courses/{course_id}/quizzes", response_model=list[QuizOut])
def list_quizzes(course_id: int, s: QuizService = Depends(quizzes), user: User = Depends(current_user)):
    return s.list_quizzes(user, course_id)


@router.post("/courses/{course_id}/quizzes", response_model=QuizOut, status_code=201)
def create_quiz(course_id: int, body: QuizIn, s: QuizService = Depends(quizzes),
                user: User = Depends(current_user)):
    return s.create_quiz(user, course_id, body)


@router.get("/quizzes/{quiz_id}", response_model=QuizOut)
def get_quiz(quiz_id: int, s: QuizService = Depends(quizzes), user: User = Depends(current_user)):
    return s.get_quiz(user, quiz_id)


@router.post("/quizzes/{quiz_id}/attempts", response_model=AttemptOut, status_code=201)
def start_attempt(quiz_id: int, s: QuizService = Depends(quizzes), user: User = Depends(current_user)):
    return s.start(quiz_id, user)


@router.get("/attempts/{attempt_id}", response_model=AttemptOut)
def get_attempt(attempt_id: int, s: QuizService = Depends(quizzes), user: User = Depends(current_user)):
    return s.get_attempt(user, attempt_id)


@router.put("/attempts/{attempt_id}/answers/{question_id}", status_code=204)
def save_answer(attempt_id: int, question_id: int, body: AnswerIn, s: QuizService = Depends(quizzes),
                user: User = Depends(current_user)):
    s.save_answer(attempt_id, question_id, body.value, user)
    return Response(status_code=204)


@router.post("/attempts/{attempt_id}/finish", response_model=AttemptOut)
def finish_attempt(attempt_id: int, s: QuizService = Depends(quizzes), user: User = Depends(current_user)):
    return s.finish(attempt_id, user)


# ---------- журнал оцінок ----------
@router.get("/courses/{course_id}/gradebook", response_model=Gradebook)
def gradebook(course_id: int, request: Request, db: Session = Depends(get_db),
              user: User = Depends(current_user)):
    svc = GradebookService(db, SqlCourseAccess(db))
    gb = svc.build(user, course_id)
    if "text/csv" in request.headers.get("accept", ""):
        if user.role == "STUDENT":
            raise AppError(403, "FORBIDDEN", "Недостатньо прав")
        return Response(svc.to_csv(gb), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="gradebook-{course_id}.csv"'})
    return gb
