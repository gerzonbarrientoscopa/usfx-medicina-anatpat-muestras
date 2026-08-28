from typing import TypeVar, Generic, Optional
from pydantic import BaseModel

T = TypeVar('T')

class SuccessResponse(BaseModel, Generic[T]):
    """Respuesta exitosa estándar"""
    success: bool = True
    message: str
    data: Optional[T] = None

class ErrorResponse(BaseModel):
    """Respuesta de error estándar"""
    success: bool = False
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None

class PaginatedResponse(BaseModel, Generic[T]):
    """Respuesta paginada"""
    success: bool = True
    data: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int
