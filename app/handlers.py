from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.errors import DomainError, Conflict, ValidationFailed


def error_response(status, code, message, details=None, headers=None):
    return JSONResponse(
        status_code=status,
        headers=headers,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or [],
                "request_id": uuid4().hex,
            }
        },
    )


def register_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError):
        codes = {"UNAUTHORIZED": 401, "FORBIDDEN": 403, "NOT_FOUND": 404,
                 "INVALID_STATE": 409, "INVALID_REQUEST": 400}
        if isinstance(exc, Conflict):
            status = 409
        elif isinstance(exc, ValidationFailed):
            status = 422
        else:
            status = codes.get(exc.code, 500)
        headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
        return error_response(status, exc.code, exc.message, exc.details, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # Никогда не возвращаем исходное значение поля, особенно пароль.
        details = [
            {
                "field": ".".join(str(item) for item in error["loc"][1:]),
                "issue": error["type"],
                "message": error["msg"],
            }
            for error in exc.errors()
        ]
        return error_response(422, "VALIDATION_ERROR", "Проверьте данные запроса", details)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        if exc.status_code == 404:
            return error_response(404, "NOT_FOUND", "Адрес не найден")
        return error_response(exc.status_code, "INVALID_REQUEST", "Некорректный запрос",
                              headers=exc.headers)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        return error_response(500, "INTERNAL_ERROR", "Внутренняя ошибка сервера")
