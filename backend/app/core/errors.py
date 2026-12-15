import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Помилка бізнес-логіки, яка повертається клієнту в єдиному форматі."""

    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.code = code
        self.message = message


def not_found(what: str = "Ресурс") -> AppError:
    return AppError(404, "NOT_FOUND", f"{what} не знайдено")


def forbidden(code: str = "FORBIDDEN", message: str = "Недостатньо прав") -> AppError:
    return AppError(403, code, message)


def _body(request: Request, code: str, message: str) -> dict:
    return {"error": code, "message": message, "request_id": getattr(request.state, "request_id", "")}


def install_error_handlers(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_id(request: Request, call_next):
        request.state.request_id = uuid.uuid4().hex[:8]
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError):
        return JSONResponse(status_code=exc.status, content=_body(request, exc.code, exc.message))

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        first = exc.errors()[0] if exc.errors() else {}
        field = ".".join(str(p) for p in first.get("loc", [])[1:])
        message = f"Некоректне поле {field}: {first.get('msg', '')}".strip()
        return JSONResponse(status_code=422, content=_body(request, "VALIDATION_ERROR", message))
