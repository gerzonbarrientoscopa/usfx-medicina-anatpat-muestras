from pydantic import validator, Field
from typing import Optional
import re

def validate_codigo(v: str, pattern: str = r'^[A-Z0-9]{3,20}$') -> str:
    """Validar formato de código"""
    if not re.match(pattern, v):
        raise ValueError(f'Código debe ser alfanumérico mayúsculas de 3-20 caracteres')
    return v

def validate_ci(v: str) -> str:
    """Validar CI boliviano"""
    if not v or len(v) < 5:
        raise ValueError('CI debe tener al menos 5 caracteres')
    return v

def validate_nombre(v: str, min_length: int = 2) -> str:
    """Validar nombre (no vacío, mínimo caracteres)"""
    if not v or len(v.strip()) < min_length:
        raise ValueError(f'Nombre debe tener al menos {min_length} caracteres')
    return v.strip()

def validate_telefono(v: str) -> str:
    """Validar teléfono"""
    if v and not re.match(r'^[0-9+\-\s()]{7,20}$', v):
        raise ValueError('Formato de teléfono inválido')
    return v

def validate_precio(v: float) -> float:
    """Validar precio (debe ser positivo)"""
    if v < 0:
        raise ValueError('El precio no puede ser negativo')
    return round(v, 2)
