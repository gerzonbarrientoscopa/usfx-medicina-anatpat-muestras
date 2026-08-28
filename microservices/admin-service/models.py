from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime
import sys
sys.path.append('/app/microservices')
from shared.validators import validate_codigo, validate_nombre, validate_telefono, validate_precio, validate_ci

# ==================== TIPOS DE MUESTRAS ====================

class TipoMuestraBase(BaseModel):
    """Base para Tipo de Muestra"""
    codigo: str = Field(..., description="Código único autoincremental")
    numero: int = Field(..., ge=1, description="Número del tipo")
    nombre: str = Field(..., min_length=2, max_length=100)
    
    @validator('codigo')
    def validate_codigo_format(cls, v):
        if v and v != "AUTO":
            return validate_codigo(v)
        return v
    
    @validator('nombre')
    def validate_nombre_format(cls, v):
        return validate_nombre(v)

class TipoMuestraCreate(TipoMuestraBase):
    pass

class TipoMuestraResponse(TipoMuestraBase):
    created_at: Optional[datetime] = None

# ==================== MUESTRAS ====================

class MuestraBase(BaseModel):
    """Base para Muestra"""
    codigo: str = Field(..., description="Código único")
    numero: int = Field(..., ge=1)
    nombre: str = Field(..., min_length=2, max_length=100)
    tipo_muestra_codigo: str
    tipo_estudio: str = Field(..., description="Citologia o Biopsia")
    
    @validator('tipo_estudio')
    def validate_tipo_estudio(cls, v):
        if v not in ['Citologia', 'Biopsia']:
            raise ValueError('Tipo de estudio debe ser Citologia o Biopsia')
        return v

class MuestraCreate(MuestraBase):
    pass

class MuestraResponse(MuestraBase):
    created_at: Optional[datetime] = None

# ==================== TARIFAS ====================

class TarifaBase(BaseModel):
    """Base para Tarifa"""
    codigo: str = Field(..., description="Código único")
    nombre: str = Field(..., min_length=2)
    precio: float = Field(..., ge=0, description="Precio en Bs.")
    nombre_descuento: str = Field(default="", max_length=100)
    monto_descuento: float = Field(default=0.0, ge=0)
    muestra_codigo: str
    vigente: bool = Field(default=True)
    
    @validator('precio', 'monto_descuento')
    def validate_precio_format(cls, v):
        return validate_precio(v)

class TarifaCreate(TarifaBase):
    pass

class TarifaResponse(TarifaBase):
    created_at: Optional[datetime] = None

# ==================== CENTROS DE SALUD ====================

class CentroSaludBase(BaseModel):
    """Base para Centro de Salud"""
    codigo: str
    nombre: str = Field(..., min_length=2)
    direccion: str = Field(..., min_length=5)
    telefono: str
    email: EmailStr
    
    @validator('telefono')
    def validate_telefono_format(cls, v):
        return validate_telefono(v)

class CentroSaludCreate(CentroSaludBase):
    pass

class CentroSaludResponse(CentroSaludBase):
    created_at: Optional[datetime] = None

# ==================== PACIENTES ====================

class PacienteBase(BaseModel):
    """Base para Paciente"""
    ci: str = Field(..., description="Cédula de Identidad")
    apellido_paterno: str = Field(..., min_length=2)
    apellido_materno: str = Field(..., min_length=2)
    nombres: str = Field(..., min_length=2)
    sexo: str = Field(..., description="Masculino o Femenino")
    fecha_nacimiento: str = Field(..., description="Formato: YYYY-MM-DD")
    direccion: str
    telefono: str
    
    @validator('ci')
    def validate_ci_format(cls, v):
        return validate_ci(v)
    
    @validator('sexo')
    def validate_sexo(cls, v):
        if v not in ['Masculino', 'Femenino']:
            raise ValueError('Sexo debe ser Masculino o Femenino')
        return v
    
    @validator('telefono')
    def validate_telefono_format(cls, v):
        return validate_telefono(v)

class PacienteCreate(PacienteBase):
    pass

class PacienteUpdate(BaseModel):
    telefono: str

class PacienteResponse(PacienteBase):
    created_at: Optional[datetime] = None

# ==================== TIPOS FLORA MICROBIANA ====================

class TipoFloraBase(BaseModel):
    """Base para Tipo Flora Microbiana"""
    codigo: str
    tipo: str = Field(..., min_length=2)
    vigente: bool = Field(default=True)

class TipoFloraCreate(TipoFloraBase):
    pass

class TipoFloraResponse(TipoFloraBase):
    created_at: Optional[datetime] = None

# ==================== DIAGNOSTICOS ====================

class DiagnosticoBase(BaseModel):
    """Base para Diagnóstico"""
    codigo: str
    diagnostico: str = Field(..., min_length=2)
    vigente: bool = Field(default=True)

class DiagnosticoCreate(DiagnosticoBase):
    pass

class DiagnosticoResponse(DiagnosticoBase):
    created_at: Optional[datetime] = None

# ==================== BETHESDA ====================

class BethesdaBase(BaseModel):
    """Base para Bethesda"""
    codigo: str
    tipo: str = Field(..., min_length=2)
    vigente: bool = Field(default=True)

class BethesdaCreate(BethesdaBase):
    pass

class BethesdaResponse(BethesdaBase):
    created_at: Optional[datetime] = None
