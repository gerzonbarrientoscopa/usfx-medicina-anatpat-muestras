from fastapi import HTTPException, status

class ServiceException(HTTPException):
    """Excepción base del servicio"""
    def __init__(self, message: str, status_code: int = status.HTTP_400_BAD_REQUEST, code: str = None):
        super().__init__(status_code=status_code, detail=message)
        self.code = code or "SERVICE_ERROR"

class ValidationException(ServiceException):
    """Error de validación"""
    def __init__(self, message: str, field: str = None):
        super().__init__(
            message=f"Error de validación{f' en {field}' if field else ''}: {message}",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="VALIDATION_ERROR"
        )

class NotFoundException(ServiceException):
    """Recurso no encontrado"""
    def __init__(self, resource: str, identifier: str = None):
        message = f"{resource} no encontrado"
        if identifier:
            message += f": {identifier}"
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND"
        )

class ConflictException(ServiceException):
    """Conflicto (ej: ya existe)"""
    def __init__(self, resource: str, field: str = None):
        message = f"{resource} ya existe"
        if field:
            message += f" con {field}"
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            code="CONFLICT"
        )

class UnauthorizedException(ServiceException):
    """No autorizado"""
    def __init__(self, message: str = "No autorizado"):
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED"
        )

class ForbiddenException(ServiceException):
    """Acceso prohibido"""
    def __init__(self, message: str = "Acceso denegado"):
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN"
        )
