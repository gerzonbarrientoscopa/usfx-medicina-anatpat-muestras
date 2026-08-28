from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime
import sys
sys.path.append('/app/microservices')
from shared.validators import validate_codigo, validate_nombre

class UsuarioBase(BaseModel):
    """Base para Usuario"""
    codigo: str = Field(..., description="Código único del usuario")
    nombre: str = Field(..., min_length=3, max_length=100)
    correo: EmailStr
    rol: str = Field(..., description="Rol: Administrador, Recepcionista, Medico")
    
    @validator('codigo')
    def validate_codigo_format(cls, v):
        return validate_codigo(v)
    
    @validator('nombre')
    def validate_nombre_format(cls, v):
        return validate_nombre(v)
    
    @validator('rol')
    def validate_rol(cls, v):
        allowed_roles = ['Administrador', 'Recepcionista', 'Medico']
        if v not in allowed_roles:
            raise ValueError(f'Rol debe ser uno de: {allowed_roles}')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "codigo": "USR001",
                "nombre": "Juan Pérez",
                "correo": "juan@ejemplo.com",
                "rol": "Medico"
            }
        }

class UsuarioCreate(UsuarioBase):
    """Crear usuario"""
    password: str = Field(..., min_length=6, description="Contraseña mínimo 6 caracteres")
    
class UsuarioUpdate(BaseModel):
    """Actualizar usuario"""
    nombre: Optional[str] = Field(None, min_length=3)
    correo: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=6)
    rol: Optional[str] = None

class UsuarioInDB(UsuarioBase):
    """Usuario en base de datos"""
    password_hash: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    is_active: bool = True

class UsuarioResponse(UsuarioBase):
    """Respuesta de usuario (sin contraseña)"""
    created_at: Optional[datetime] = None
    is_active: bool = True

class LoginRequest(BaseModel):
    """Request de login"""
    correo: EmailStr
    password: str

class LoginResponse(BaseModel):
    """Respuesta de login"""
    token: str
    usuario: UsuarioResponse
    expires_in: int = 86400  # 24 horas en segundos
