from fastapi import FastAPI, Depends, Query, status
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import Optional
import sys
import os
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime, timezone

sys.path.append('/app/microservices')
from shared.database import get_database
from shared.security import get_current_user
from shared.exceptions import NotFoundException, ConflictException, UnauthorizedException
from shared.responses import SuccessResponse
from models import *

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

app = FastAPI(
    title="Admin Service",
    description="Microservicio de Gestión Administrativa",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency para obtener la DB de admin
async def get_admin_db():
    async for db in get_database("admin_db"):
        yield db

# Helper para requerir rol admin
async def require_admin(current_user: dict = Depends(get_current_user)):
    if current_user.get("rol") != "Administrador":
        raise UnauthorizedException("Requiere rol Administrador")
    return current_user

# Helper para generar código autoincremental
async def generate_codigo(db: AsyncIOMotorDatabase, collection: str, prefix: str) -> str:
    """Generar código autoincremental (ej: TM0001, MUE001, etc.)"""
    last_doc = await db[collection].find_one(
        {"codigo": {"$regex": f"^{prefix}\\d+$"}},
        {"codigo": 1},
        sort=[("codigo", -1)]
    )
    if last_doc and last_doc.get("codigo"):
        last_num = int(last_doc["codigo"][len(prefix):])
        return f"{prefix}{last_num + 1:04d}"
    return f"{prefix}0001"

# ==================== TIPOS DE MUESTRAS ====================

@app.get("/api/tipos-muestras", response_model=SuccessResponse[list[TipoMuestraResponse]])
async def list_tipos_muestras(
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(get_current_user)
):
    """Listar tipos de muestras"""
    tipos = await db.tipos_muestras.find({}, {"_id": 0}).to_list(1000)
    return SuccessResponse(
        message="Tipos de muestras obtenidos",
        data=[TipoMuestraResponse(**t) for t in tipos]
    )

@app.post("/api/tipos-muestras", 
          response_model=SuccessResponse[TipoMuestraResponse],
          status_code=status.HTTP_201_CREATED)
async def create_tipo_muestra(
    tipo: TipoMuestraCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Crear tipo de muestra con código autoincremental"""
    # Generar código si es AUTO o vacío
    if not tipo.codigo or tipo.codigo == "AUTO":
        tipo.codigo = await generate_codigo(db, "tipos_muestras", "TM")
    
    # Verificar si ya existe
    existing = await db.tipos_muestras.find_one({"codigo": tipo.codigo})
    if existing:
        raise ConflictException("Tipo de muestra", "código")
    
    tipo_dict = tipo.model_dump()
    tipo_dict["created_at"] = datetime.now(timezone.utc)
    await db.tipos_muestras.insert_one(tipo_dict)
    
    return SuccessResponse(
        message="Tipo de muestra creado exitosamente",
        data=TipoMuestraResponse(**tipo_dict)
    )

@app.put("/api/tipos-muestras/{codigo}", response_model=SuccessResponse[TipoMuestraResponse])
async def update_tipo_muestra(
    codigo: str,
    tipo: TipoMuestraCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Actualizar tipo de muestra"""
    result = await db.tipos_muestras.update_one(
        {"codigo": codigo},
        {"$set": tipo.model_dump()}
    )
    if result.matched_count == 0:
        raise NotFoundException("Tipo de muestra", codigo)
    
    updated = await db.tipos_muestras.find_one({"codigo": codigo}, {"_id": 0})
    return SuccessResponse(
        message="Tipo de muestra actualizado",
        data=TipoMuestraResponse(**updated)
    )

@app.delete("/api/tipos-muestras/{codigo}", response_model=SuccessResponse[None])
async def delete_tipo_muestra(
    codigo: str,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Eliminar tipo de muestra"""
    result = await db.tipos_muestras.delete_one({"codigo": codigo})
    if result.deleted_count == 0:
        raise NotFoundException("Tipo de muestra", codigo)
    return SuccessResponse(message="Tipo de muestra eliminado")

# ==================== MUESTRAS ====================

@app.get("/api/muestras", response_model=SuccessResponse[list[MuestraResponse]])
async def list_muestras(
    tipo_muestra_codigo: Optional[str] = Query(None),
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(get_current_user)
):
    """Listar muestras, opcionalmente filtrar por tipo"""
    query = {}
    if tipo_muestra_codigo:
        query["tipo_muestra_codigo"] = tipo_muestra_codigo
    
    muestras = await db.muestras.find(query, {"_id": 0}).to_list(1000)
    return SuccessResponse(
        message="Muestras obtenidas",
        data=[MuestraResponse(**m) for m in muestras]
    )

@app.post("/api/muestras",
          response_model=SuccessResponse[MuestraResponse],
          status_code=status.HTTP_201_CREATED)
async def create_muestra(
    muestra: MuestraCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Crear muestra con código autoincremental"""
    if not muestra.codigo or muestra.codigo == "AUTO":
        muestra.codigo = await generate_codigo(db, "muestras", "MUE")
    
    existing = await db.muestras.find_one({"codigo": muestra.codigo})
    if existing:
        raise ConflictException("Muestra", "código")
    
    muestra_dict = muestra.model_dump()
    muestra_dict["created_at"] = datetime.now(timezone.utc)
    await db.muestras.insert_one(muestra_dict)
    
    return SuccessResponse(
        message="Muestra creada exitosamente",
        data=MuestraResponse(**muestra_dict)
    )

@app.put("/api/muestras/{codigo}", response_model=SuccessResponse[MuestraResponse])
async def update_muestra(
    codigo: str,
    muestra: MuestraCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Actualizar muestra"""
    result = await db.muestras.update_one(
        {"codigo": codigo},
        {"$set": muestra.model_dump()}
    )
    if result.matched_count == 0:
        raise NotFoundException("Muestra", codigo)
    
    updated = await db.muestras.find_one({"codigo": codigo}, {"_id": 0})
    return SuccessResponse(
        message="Muestra actualizada",
        data=MuestraResponse(**updated)
    )

@app.delete("/api/muestras/{codigo}", response_model=SuccessResponse[None])
async def delete_muestra(
    codigo: str,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Eliminar muestra"""
    result = await db.muestras.delete_one({"codigo": codigo})
    if result.deleted_count == 0:
        raise NotFoundException("Muestra", codigo)
    return SuccessResponse(message="Muestra eliminada")

# ==================== TARIFAS ====================

@app.get("/api/tarifas", response_model=SuccessResponse[list[TarifaResponse]])
async def list_tarifas(
    muestra_codigo: Optional[str] = Query(None),
    vigente: Optional[bool] = Query(None),
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(get_current_user)
):
    """Listar tarifas con filtros opcionales"""
    query = {}
    if muestra_codigo:
        query["muestra_codigo"] = muestra_codigo
    if vigente is not None:
        query["vigente"] = vigente
    
    tarifas = await db.tarifas.find(query, {"_id": 0}).to_list(1000)
    return SuccessResponse(
        message="Tarifas obtenidas",
        data=[TarifaResponse(**t) for t in tarifas]
    )

@app.post("/api/tarifas",
          response_model=SuccessResponse[TarifaResponse],
          status_code=status.HTTP_201_CREATED)
async def create_tarifa(
    tarifa: TarifaCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Crear tarifa con código autoincremental"""
    if not tarifa.codigo or tarifa.codigo == "AUTO":
        tarifa.codigo = await generate_codigo(db, "tarifas", "TAR")
    
    existing = await db.tarifas.find_one({"codigo": tarifa.codigo})
    if existing:
        raise ConflictException("Tarifa", "código")
    
    tarifa_dict = tarifa.model_dump()
    tarifa_dict["created_at"] = datetime.now(timezone.utc)
    await db.tarifas.insert_one(tarifa_dict)
    
    return SuccessResponse(
        message="Tarifa creada exitosamente",
        data=TarifaResponse(**tarifa_dict)
    )

@app.put("/api/tarifas/{codigo}", response_model=SuccessResponse[TarifaResponse])
async def update_tarifa(
    codigo: str,
    tarifa: TarifaCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Actualizar tarifa"""
    result = await db.tarifas.update_one(
        {"codigo": codigo},
        {"$set": tarifa.model_dump()}
    )
    if result.matched_count == 0:
        raise NotFoundException("Tarifa", codigo)
    
    updated = await db.tarifas.find_one({"codigo": codigo}, {"_id": 0})
    return SuccessResponse(
        message="Tarifa actualizada",
        data=TarifaResponse(**updated)
    )

@app.delete("/api/tarifas/{codigo}", response_model=SuccessResponse[None])
async def delete_tarifa(
    codigo: str,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Eliminar tarifa"""
    result = await db.tarifas.delete_one({"codigo": codigo})
    if result.deleted_count == 0:
        raise NotFoundException("Tarifa", codigo)
    return SuccessResponse(message="Tarifa eliminada")

# ==================== CONTINUAR EN SIGUIENTE ARCHIVO... ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
