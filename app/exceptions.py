"""Власні винятки. Контролери їх не ловлять: їх перетворює на JSON глобальний обробник."""


class AppError(Exception):
    status = 500

    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details


class ValidationError(AppError):      # 400: некоректні вхідні дані
    status = 400


class NotFoundError(AppError):        # 404: запис не знайдено
    status = 404


class ConflictError(AppError):        # 409: порушення унікальності / залежні записи
    status = 409
