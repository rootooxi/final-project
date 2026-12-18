class DomainError(Exception):
    code = "INTERNAL_ERROR"
    message = "Внутренняя ошибка сервера"


class Unauthorized(DomainError):
    code = "UNAUTHORIZED"
    message = "Требуется действительный токен"


class InvalidCredentials(Unauthorized):
    message = "Неверный логин или пароль"


class Forbidden(DomainError):
    code = "FORBIDDEN"
    message = "Недостаточно прав для этой операции"


class NotFound(DomainError):
    code = "NOT_FOUND"
    message = "Запись не найдена"
