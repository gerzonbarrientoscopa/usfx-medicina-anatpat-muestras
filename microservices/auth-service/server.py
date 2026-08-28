from fastapi import FastAPI, Depends, Response, status
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorDatabase
import sys
import os
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime, timezone

sys.path.append('/app/microservices')
from shared.database import get_database
from shared.security import hash_password, verify_password, create_access_token, get_current_user
from shared.exceptions import NotFoundException, ConflictException, UnauthorizedException, ValidationException
from shared.responses import SuccessResponse
from models import (
    UsuarioCreate, UsuarioUpdate, UsuarioResponse, LoginRequest, LoginResponse, UsuarioInDB
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

app = FastAPI(
    title="Auth Service",
    description="Microservicio de Autenticación y Gestión de Usuarios",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency para obtener la DB de auth
async def get_auth_db():
    async for db in get_database("auth_db"):
        yield db

# ==================== ENDPOINTS ====================

@app.post("/api/auth/login", response_model=LoginResponse, 
          summary="Iniciar sesión",
          responses={
              200: {"description": "Login exitoso"},
              401: {"description": "Credenciales inválidas"}
          })
async def login(request: LoginRequest, db: AsyncIOMotorDatabase = Depends(get_auth_db)):
    """Autenticar usuario y obtener token JWT"""
    user = await db.usuarios.find_one({"correo": request.correo}, {"_id": 0})
    if not user:
        raise UnauthorizedException("Credenciales inválidas")
    
    if not user.get('is_active', True):
        raise UnauthorizedException("Usuario inactivo")
    
    if not verify_password(request.password, user["password_hash"]):
        raise UnauthorizedException("Credenciales inválidas")
    
    token = create_access_token({"sub": user["correo"], "rol": user["rol"], "codigo": user["codigo"]})
    user_response = UsuarioResponse(**user)
    
    return LoginResponse(token=token, usuario=user_response)

@app.get("/api/auth/me", response_model=UsuarioResponse,
         summary="Obtener usuario actual")
async def get_me(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_auth_db)
):
    """Obtener información del usuario autenticado"""
    user = await db.usuarios.find_one({"correo": current_user["sub"]}, {"_id": 0, "password_hash": 0})
    if not user:
        raise NotFoundException("Usuario")
    return UsuarioResponse(**user)

@app.get("/api/usuarios", response_model=SuccessResponse[list[UsuarioResponse]],
         summary="Listar usuarios")
async def list_usuarios(
    skip: int = 0,
    limit: int = 100,
    db: AsyncIOMotorDatabase = Depends(get_auth_db),
    current_user: dict = Depends(get_current_user)
):
    """Listar todos los usuarios (solo Administrador)"""
    if current_user.get("rol") != "Administrador":
        raise UnauthorizedException("Requiere rol Administrador")
    
    usuarios = await db.usuarios.find({}, {"_id": 0, "password_hash": 0}).skip(skip).limit(limit).to_list(limit)
    return SuccessResponse(
        message="Usuarios obtenidos exitosamente",
        data=[UsuarioResponse(**u) for u in usuarios]
    )

@app.post("/api/usuarios", 
          response_model=SuccessResponse[UsuarioResponse],
          status_code=status.HTTP_201_CREATED,
          summary="Crear usuario")
async def create_usuario(
    usuario: UsuarioCreate,
    db: AsyncIOMotorDatabase = Depends(get_auth_db),
    current_user: dict = Depends(get_current_user)
):
    """Crear nuevo usuario (solo Administrador)"""
    if current_user.get("rol") != "Administrador":
        raise UnauthorizedException("Requiere rol Administrador")
    
    # Verificar si ya existe
    existing = await db.usuarios.find_one(
        {"$or": [{"codigo": usuario.codigo}, {"correo": usuario.correo}]}
    )
    if existing:
        field = "código" if existing.get("codigo") == usuario.codigo else "correo"
        raise ConflictException("Usuario", field)
    
    # Generar código autoincremental si no se proporciona o es vacío
    if not usuario.codigo or usuario.codigo == "AUTO":
        last_user = await db.usuarios.find_one(
            {"codigo": {"$regex": r"^USR\d+$"}},
            {"codigo": 1},
            sort=[("codigo", -1)]
        )
        if last_user and last_user.get("codigo"):
            last_num = int(last_user["codigo"][3:])
            usuario.codigo = f"USR{last_num + 1:04d}"
        else:
            usuario.codigo = "USR0001"
    
    # Crear usuario
    user_dict = usuario.model_dump()
    password = user_dict.pop("password")
    user_dict["password_hash"] = hash_password(password)
    user_dict["created_at"] = datetime.now(timezone.utc)
    user_dict["is_active"] = True
    
    await db.usuarios.insert_one(user_dict)
    
    return SuccessResponse(
        message="Usuario creado exitosamente",
        data=UsuarioResponse(**user_dict)
    )

@app.put("/api/usuarios/{codigo}",
         response_model=SuccessResponse[UsuarioResponse],
         summary="Actualizar usuario")
async def update_usuario(
    codigo: str,
    usuario: UsuarioUpdate,
    db: AsyncIOMotorDatabase = Depends(get_auth_db),
    current_user: dict = Depends(get_current_user)
):
    """Actualizar usuario existente (solo Administrador)"""
    if current_user.get("rol") != "Administrador":
        raise UnauthorizedException("Requiere rol Administrador")
    
    update_data = {k: v for k, v in usuario.model_dump().items() if v is not None}
    if not update_data:
        raise ValidationException("No hay datos para actualizar")
    
    if "password" in update_data:
        password = update_data.pop("password")
        update_data["password_hash"] = hash_password(password)
    
    update_data["updated_at"] = datetime.now(timezone.utc)
    
    result = await db.usuarios.update_one({"codigo": codigo}, {"$set": update_data})
    if result.matched_count == 0:
        raise NotFoundException("Usuario", codigo)
    
    updated = await db.usuarios.find_one({"codigo": codigo}, {"_id": 0, "password_hash": 0})
    return SuccessResponse(
        message="Usuario actualizado exitosamente",
        data=UsuarioResponse(**updated)
    )

@app.delete("/api/usuarios/{codigo}",
            response_model=SuccessResponse[None],
            summary="Eliminar usuario")
async def delete_usuario(
    codigo: str,
    db: AsyncIOMotorDatabase = Depends(get_auth_db),
    current_user: dict = Depends(get_current_user)
):
    """Eliminar usuario (solo Administrador)"""
    if current_user.get("rol") != "Administrador":
        raise UnauthorizedException("Requiere rol Administrador")
    
    result = await db.usuarios.delete_one({"codigo": codigo})
    if result.deleted_count == 0:
        raise NotFoundException("Usuario", codigo)
    
    return SuccessResponse(message="Usuario eliminado exitosamente")

# ==================== STARTUP ====================

@app.on_event("startup")
async def create_admin_user():
    """Crear usuario administrador por defecto"""
    async for db in get_database("auth_db"):
        admin = await db.usuarios.find_one({"rol": "Administrador"}, {"_id": 0})
        if not admin:
            admin_user = {
                "codigo": "ADMIN001",
                "nombre": "Administrador",
                "correo": "admin@patologia.com",
                "password_hash": hash_password("admin123"),
                "rol": "Administrador",
                "created_at": datetime.now(timezone.utc),
                "is_active": True
            }
            await db.usuarios.insert_one(admin_user)
            print("Usuario administrador creado: admin@patologia.com / admin123")
        break

@app.on_event("shutdown")
async def shutdown():
    from shared.database import Database
    await Database.close_database_connection()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
