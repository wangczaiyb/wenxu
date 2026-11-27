class AppError(Exception):
    def __init__(self, message: str, code: int = 1, http_status: int = 400):
        self.message = message
        self.code = code
        self.http_status = http_status
        super().__init__(message)


class NotFoundError(AppError):
    def __init__(self, message: str = "资源不存在"):
        super().__init__(message, code=404, http_status=404)


class PermissionError_(AppError):
    def __init__(self, message: str = "无权访问该资源"):
        super().__init__(message, code=403, http_status=403)


class UnauthorizedError(AppError):
    def __init__(self, message: str = "请先登录"):
        super().__init__(message, code=401, http_status=401)


class ValidationError(AppError):
    def __init__(self, message: str):
        super().__init__(message, code=422, http_status=422)