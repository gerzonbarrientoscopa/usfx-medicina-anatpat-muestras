import os
import logging
import bcrypt
import jwt
import uuid
import asyncio
from ipaddress import ip_address, ip_network
from jwt.exceptions import InvalidTokenError
from dotenv import load_dotenv
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Response, Query, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from motor.motor_asyncio import AsyncIOMotorClient
from pathlib import Path
from datetime import date, datetime, timezone, timedelta
from typing import List, Optional, Literal

from fastapi import Request
from fastapi.responses import JSONResponse

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

# ----------------------------- CONFIG -----------------------------
# Este módulo es exclusivamente el backend MongoDB.
DB_NAME = os.getenv("DB_NAME", "patologia_db")
# JWT Configuration
JWT_SECRET_KEY = os.environ["JWT_SECRET"]
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRES_MIN = 60 * 8
# User Enviroment Configuration
ADMIN_EMAIL = os.environ["ADMIN_EMAIL"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
ADMIN_NAME = os.environ["ADMIN_NAME"]

# ----------------------------- DB -----------------------------
MONGO_URL = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

# ----------------------------- APP -----------------------------
app = FastAPI()
api = APIRouter(prefix="/api")
# Security
security = HTTPBearer()


# ----------------------------- MODELS -----------------------------
class UserPublic(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    email: EmailStr
    nombre: str
    rol: Literal["Administrador", "Recepcionista", "Medico", "Estadistica"]
    created_at: Optional[str] = None
    cu: Optional[str] = None


class UserCreate(BaseModel):
    email: EmailStr
    nombre: str
    password: str = Field(min_length=4)
    rol: Literal["Administrador", "Recepcionista", "Medico", "Estadistica"]
    cu: Optional[str] = Field(default=None, max_length=128)


class UserUpdate(BaseModel):
    nombre: Optional[str] = None
    rol: Optional[
        Literal["Administrador", "Recepcionista", "Medico", "Estadistica"]
    ] = None
    password: Optional[str] = Field(default=None, min_length=4)
    cu: Optional[str] = Field(default=None, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    token: str
    usuario: UserPublic


class SSOLoginRequest(BaseModel):
    cu: str = Field(min_length=1, max_length=128)
    hu: int = Field(ge=0, le=86399)
    nu: Optional[str] = Field(default=None, max_length=256)
    iu: Optional[str] = Field(default=None, max_length=256)


class TipoMuestraBase(BaseModel):
    numero: int
    nombre: str


class TipoMuestraCreate(TipoMuestraBase):
    pass


class TipoMuestra(TipoMuestraBase):
    id: str


class MuestraBase(BaseModel):
    numero: int
    nombre: str
    tipo_estudio: str  # Citologia o Biopsia
    tipo_muestra_id: str


class MuestraCreate(MuestraBase):
    pass


class Muestra(MuestraBase):
    id: str


class TarifaBase(BaseModel):
    nombre: str
    precio: float
    nombre_descuento: str = ""
    monto_descuento: float = 0.0
    muestra_id: str
    vigente: bool = True


class TarifaCreate(TarifaBase):
    pass


class Tarifa(TarifaBase):
    id: str


class CentroSaludBase(BaseModel):
    nombre: str
    direccion: str
    telefono: str
    email: EmailStr


class CentroSaludCreate(CentroSaludBase):
    pass


class CentroSalud(CentroSaludBase):
    id: str


class PacienteBase(BaseModel):
    ci: str
    apellido_paterno: str
    apellido_materno: str
    nombres: str
    sexo: str  # Femenino, Masculino
    fecha_nacimiento: str
    direccion: str
    telefono: str


class PacienteCreate(PacienteBase):
    pass


class Paciente(PacienteBase):
    pass


class PacienteUpdate(BaseModel):
    telefono: str


class TipoFloraMicrobianaBase(BaseModel):
    tipo: str
    vigente: bool


class TipoFloraMicrobianaCreate(TipoFloraMicrobianaBase):
    pass


class TipoFloraMicrobiana(TipoFloraMicrobianaBase):
    id: str


class DiagnosticoBase(BaseModel):
    diagnostico: str
    vigente: bool


class DiagnosticoCreate(DiagnosticoBase):
    pass


class Diagnostico(DiagnosticoBase):
    id: str


class BethesdaBase(BaseModel):
    tipo: str
    vigente: bool


class BethesdaCreate(BethesdaBase):
    pass


class Bethesda(BethesdaBase):
    id: str


class EstudioBase(BaseModel):
    tipo_estudio: str  # Biopsia o Citologia
    paciente_ci: str
    muestra_id: str
    tarifa_id: str
    cantidad: int = 1
    precio_final: float
    medico_solicitante: str
    centro_salud_id: str
    cod_factura_centro: str = ""


class EstudioCreate(EstudioBase):
    pass


class Estudio(EstudioBase):
    codigo: str  # B-0001-2025 o C-0001-2025
    fecha_recepcion: str
    hora_recepcion: str


class ResultadoBiopsiaBase(BaseModel):
    estudio_codigo: str
    material: str
    diagnostico_clinico: str
    examen_macroscopico: str
    examen_microscopico: str
    diagnostico: str
    sugerencias: str


class ResultadoBiopsiaCreate(ResultadoBiopsiaBase):
    pass


class ResultadoBiopsia(ResultadoBiopsiaBase):
    fecha_llenado: str
    hora_llenado: str
    usuario_id: str
    finalizado: bool = False


class ResultadoCitologiaBase(BaseModel):    
    estudio_codigo: str
    resultado_muestra: str  # Satisfactorio, Insatisfactorio
    causa_insatisfactorio: str
    diagnostico_clinico: str
    bethesda: List[str]
    flora_microbiana_id: str
    diagnostico: str
    sugerencias: str    


class ResultadoCitologiaCreate(ResultadoCitologiaBase):
   pass

class ResultadoCitologia(ResultadoCitologiaBase):    
    fecha_llenado: str
    hora_llenado: str
    usuario_id: str
    finalizado: bool = False
# ----------------------------- HELPERS -----------------------------
def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )
    except Exception:
        return False


def crear_respuesta_paginada(elementos: list, total: int, pag: int, tam: int) -> dict:
    return {
        "items": elementos,
        "total": total,
        "page": pag,
        "size": tam,
        "pages": max(1, (total + tam - 1) // tam),
    }


async def obtener_pagina(
    coleccion,
    filtro: dict,
    proyeccion: Optional[dict],
    orden: list,
    pag: int,
    tam: int,
) -> dict:
    total = await coleccion.count_documents(filtro)
    cursor = coleccion.find(filtro, proyeccion)
    if orden:
        cursor = cursor.sort(orden)
    cursor = cursor.skip((pag - 1) * tam).limit(tam)
    elementos = await cursor.to_list(tam)
    return crear_respuesta_paginada(elementos, total, pag, tam)


def create_access_token(
    user_id: str,
    email: str,
    rol: str,
    metodo_autenticacion: Optional[str] = None,
) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "rol": rol,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRES_MIN),
        "type": "access",
    }
    if metodo_autenticacion:
        payload["auth_method"] = metodo_autenticacion
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def validar_red_institucional(request: Request) -> None:
    redes_configuradas = os.getenv("REDES_CONFIABLES_SSO", "").strip()
    if not redes_configuradas:
        raise HTTPException(
            status_code=503,
            detail="El acceso institucional no está configurado para una red confiable.",
        )
    origen = request.client.host if request.client else ""
    try:
        ip_origen = ip_address(origen)
    except ValueError as error:
        raise HTTPException(
            status_code=403, detail="Origen de acceso institucional no autorizado."
        ) from error
    try:
        redes = [
            ip_network(red.strip(), strict=False)
            for red in redes_configuradas.split(",")
            if red.strip()
        ]
    except ValueError as error:
        raise HTTPException(
            status_code=503,
            detail="La configuración de la red institucional no es válida.",
        ) from error
    if not redes or any(red.prefixlen == 0 for red in redes):
        raise HTTPException(
            status_code=503,
            detail="La configuración de la red institucional no es válida.",
        )
    if not any(ip_origen in red for red in redes):
        raise HTTPException(
            status_code=403, detail="Origen de acceso institucional no autorizado."
        )


def validar_hora_institucional(
    hu: int, segundos_actuales: Optional[int] = None
) -> None:
    if segundos_actuales is None:
        ahora = datetime.now(timezone.utc)
        segundos_actuales = ahora.hour * 3600 + ahora.minute * 60 + ahora.second
    segundos_transcurridos = (segundos_actuales - hu) % 86400
    if segundos_transcurridos > 60:
        raise HTTPException(
            status_code=401, detail="El enlace institucional expiró."
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        email = payload.get("email")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Token inválido.")
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido.")

    user = await db.usuarios.find_one({"email": email}, {"_id": 0})
    if user is None:
        raise HTTPException(status_code=401, detail="Usuario no encontrado.")
    return user


def require_roles(*allowed: str):
    async def _dep(user: dict = Depends(get_current_user)) -> dict:
        if user.get("rol") not in allowed:
            raise HTTPException(
                status_code=403, detail="Sin permisos para esta acción."
            )
        return user

    return _dep


# ----------------------------- AUTH ENDPOINTS -----------------------------
@api.post("/auth/login", response_model=LoginResponse, status_code=status.HTTP_200_OK)
async def login(body: LoginRequest, response: Response):
    email = body.email.lower().strip()
    user = await db.usuarios.find_one({"email": email}, {"_id": 0})
    # Evitar revelar si el usuario existe o no
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales inválidas."
        )

    # Verificar contraseña
    if not verify_password(body.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales inválidas."
        )

    # Crear JWT
    token = create_access_token(user["id"], user["email"], user["rol"])
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=ACCESS_TOKEN_EXPIRES_MIN * 60,
        path="/",
    )
    return {
        "token": token,
        "usuario": {
            "id": user["id"],
            "email": user["email"],
            "nombre": user["nombre"],
            "rol": user["rol"],
        },
    }


@api.post("/auth/sso", response_model=LoginResponse)
async def acceso_institucional(
    solicitud: SSOLoginRequest, respuesta: Response, request: Request
):
    validar_red_institucional(request)
    validar_hora_institucional(solicitud.hu)
    cu = solicitud.cu.strip()
    if not cu:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso institucional inválido.",
        )
    usuario = await db.usuarios.find_one(
        {"cu": cu},
        {
            "_id": 0,
            "id": 1,
            "email": 1,
            "nombre": 1,
            "rol": 1,
            "created_at": 1,
            "cu": 1,
        },
    )
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso institucional inválido.",
        )
    token = create_access_token(
        usuario["id"],
        usuario["email"],
        usuario["rol"],
        metodo_autenticacion="sso",
    )
    respuesta.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=ACCESS_TOKEN_EXPIRES_MIN * 60,
        path="/",
    )
    return {"token": token, "usuario": UserPublic(**usuario)}


@api.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    return {"ok": True}


@api.get("/auth/me", response_model=UserPublic)
async def me(user: dict = Depends(get_current_user)):
    return UserPublic(**user)


# ----------------------------- Users CRUD (admin) -----------------------------
@api.get("/usuarios")
async def list_users(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(require_roles("Administrador")),
):
    pagina = await obtener_pagina(
        db.usuarios,
        {},
        {"_id": 0, "password_hash": 0},
        [("created_at", -1)],
        pag,
        tam,
    )
    pagina["items"] = [UserPublic(**usuario) for usuario in pagina["items"]]
    return pagina


@api.get("/usuarios/list")
async def list_users_minimal(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(get_current_user),
):
    """Lista mínima de usuarios (id, name, role) — disponible a todos los autenticados
    para alimentar el filtro 'Registrado por' en búsqueda y reportes."""
    return await obtener_pagina(
        db.usuarios,
        {},
        {"_id": 0, "id": 1, "nombre": 1, "rol": 1},
        [("nombre", 1)],
        pag,
        tam,
    )


@api.post("/usuarios", response_model=UserPublic, status_code=201)
async def create_user(
    usuario: UserCreate, _: dict = Depends(require_roles("Administrador"))
):
    email = usuario.email.lower().strip()
    codigo_universitario = usuario.cu.strip() if usuario.cu else None
    existing = await db.usuarios.find_one({"email": email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="El email ya está registrado.")
    if codigo_universitario and await db.usuarios.find_one(
        {"cu": codigo_universitario}, {"_id": 0}
    ):
        raise HTTPException(status_code=400, detail="El C.U. ya está registrado.")
    while True:
        id = str(uuid.uuid4())
        existing = await db.usuarios.find_one({"id": id}, {"_id": 0})
        if not existing:
            break

    doc = {
        "id": id,
        "email": email,
        "nombre": usuario.nombre,
        "rol": usuario.rol,
        "password_hash": hash_password(usuario.password),
        "created_at": iso(datetime.now(timezone.utc)),
        "cu": codigo_universitario,
    }
    await db.usuarios.insert_one(doc)
    return UserPublic(
        id=doc["id"],
        email=doc["email"],
        nombre=doc["nombre"],
        rol=doc["rol"],
        created_at=doc["created_at"],
        cu=doc["cu"],
    )


@api.put("/usuarios/{user_id}", response_model=UserPublic)
async def update_user(
    user_id: str, usuario: UserUpdate, _: dict = Depends(require_roles("Administrador"))
):
    update = {}
    if usuario.nombre is not None:
        update["nombre"] = usuario.nombre
    if usuario.rol is not None:
        update["rol"] = usuario.rol
    if usuario.cu is not None:
        cu = usuario.cu.strip() or None
        if cu:
            existente = await db.usuarios.find_one({"cu": cu}, {"_id": 0})
            if existente and existente.get("id") != user_id:
                raise HTTPException(status_code=400, detail="El C.U. ya está registrado.")
        update["cu"] = cu
    if usuario.password:
        update["password_hash"] = hash_password(usuario.password)
    if not update:
        raise HTTPException(status_code=400, detail="Sin cambios.")
    res = await db.usuarios.update_one({"id": user_id}, {"$set": update})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    userUpdate = await db.usuarios.find_one(
        {"id": user_id}, {"_id": 0, "password_hash": 0}
    )
    return UserPublic(**userUpdate)


@api.delete("/usuarios/{user_id}")
async def delete_user(
    user_id: str, current: dict = Depends(require_roles("Administrador"))
):
    if user_id == current["id"]:
        raise HTTPException(
            status_code=400, detail="No puedes eliminar tu propio usuario."
        )
    target = await db.usuarios.find_one({"id": user_id}, {"_id": 0})
    if not target:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    if target.get("email") == ADMIN_EMAIL:
        raise HTTPException(
            status_code=400, detail="No puedes eliminar el admin principal."
        )
    if await db.resultados_biopsia.find_one({"usuario_id": user_id}, {"_id": 0}) or await db.resultados_citologia.find_one(
        {"usuario_id": user_id}, {"_id": 0}
    ):
        raise HTTPException(
            status_code=400,
            detail="No se puede eliminar: el usuario registró resultados médicos.",
        )
    await db.usuarios.delete_one({"id": user_id})
    return {"ok": True}
    # return {"message": "Usuario eliminado."}


# ----------------------------- CRUD Tipos Muestras -----------------------------
@api.get("/tipos-muestras")
async def list_tipos_muestras(
    q: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(get_current_user),
):
    filt = {}
    if q:
        filt = {
            "$or": [
                {"nombre": {"$regex": q, "$options": "i"}},
            ]
        }
    return await obtener_pagina(
        db.tipos_muestras, filt, {"_id": 0}, [("nombre", 1)], pag, tam
    )


@api.post("/tipos-muestras", response_model=TipoMuestra)
async def create_tipo_muestra(
    tipo: TipoMuestraCreate, _: dict = Depends(require_roles("Administrador"))
):
    existing = await db.tipos_muestras.find_one({"nombre": tipo.nombre})
    if existing:
        raise HTTPException(status_code=400, detail="Tipo de muestra ya existe.")
    while True:
        id = str(uuid.uuid4())
        existing = await db.tipos_muestras.find_one({"id": id}, {"_id": 0})
        if not existing:
            break

    tipo_dict = tipo.model_dump()
    tipo_dict["id"] = id
    await db.tipos_muestras.insert_one(tipo_dict)
    return TipoMuestra(**tipo_dict)


@api.put("/tipos-muestras/{tipo_id}", response_model=TipoMuestra)
async def update_tipo_muestra(
    tipo_id: str,
    tipo: TipoMuestraCreate,
    _: dict = Depends(require_roles("Administrador")),
):
    update = {}
    if tipo.numero is not None:
        update["numero"] = tipo.numero
    if tipo.nombre is not None:
        update["nombre"] = tipo.nombre
    if not update:
        raise HTTPException(status_code=400, detail="Sin cambios.")
    if "nombre" in update:
        existente = await db.tipos_muestras.find_one(
            {"nombre": update["nombre"]}, {"_id": 0}
        )
        if existente and existente.get("id") != tipo_id:
            raise HTTPException(status_code=400, detail="Tipo de muestra ya existe.")
    res = await db.tipos_muestras.update_one({"id": tipo_id}, {"$set": update})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Tipo de muestra no encontrado.")
    tipoUpdate = await db.tipos_muestras.find_one({"id": tipo_id}, {"_id": 0})
    return TipoMuestra(**tipoUpdate)


@api.delete("/tipos-muestras/{tipo_id}")
async def delete_tipo_muestra(
    tipo_id: str, _: dict = Depends(require_roles("Administrador"))
):
    target = await db.tipos_muestras.find_one({"id": tipo_id}, {"_id": 0})
    if not target:
        raise HTTPException(status_code=404, detail="Tipo de muestra no encontrado.")
    if await db.muestras.find_one({"tipo_muestra_id": tipo_id}, {"_id": 0}):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene muestras registradas."
        )
    await db.tipos_muestras.delete_one({"id": tipo_id})
    return {"ok": True}


# ----------------------------- CRUD Muestras -----------------------------
@api.get("/muestras")
async def list_muestras(
    tipo_muestra_id: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(get_current_user),
):
    filt = {}
    if tipo_muestra_id:
        filt = {"tipo_muestra_id": tipo_muestra_id}
    return await obtener_pagina(
        db.muestras, filt, {"_id": 0}, [("nombre", 1)], pag, tam
    )


@api.post("/muestras", response_model=Muestra)
async def create_muestra(
    muestra: MuestraCreate, _: dict = Depends(require_roles("Administrador"))
):
    if not await db.tipos_muestras.find_one(
        {"id": muestra.tipo_muestra_id}, {"_id": 0}
    ):
        raise HTTPException(status_code=404, detail="Tipo de muestra no encontrado.")
    existing = await db.muestras.find_one({"nombre": muestra.nombre}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Muestra ya existe.")
    while True:
        id = str(uuid.uuid4())
        existing = await db.muestras.find_one({"id": id}, {"_id": 0})
        if not existing:
            break
    muestra_dict = muestra.model_dump()
    muestra_dict["id"] = id
    await db.muestras.insert_one(muestra_dict)
    return Muestra(**muestra_dict)


@api.put("/muestras/{muestra_id}", response_model=Muestra)
async def update_muestra(
    muestra_id: str,
    muestra: MuestraCreate,
    _: dict = Depends(require_roles("Administrador")),
):
    update = {}
    if muestra.numero is not None:
        update["numero"] = muestra.numero
    if muestra.nombre is not None:
        update["nombre"] = muestra.nombre
    if not update:
        raise HTTPException(status_code=400, detail="Sin cambios.")
    if "nombre" in update:
        existente = await db.muestras.find_one(
            {"nombre": update["nombre"]}, {"_id": 0}
        )
        if existente and existente.get("id") != muestra_id:
            raise HTTPException(status_code=400, detail="Muestra ya existe.")
    res = await db.muestras.update_one({"id": muestra_id}, {"$set": update})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    muestraUpdate = await db.muestras.find_one({"id": muestra_id}, {"_id": 0})
    return Muestra(**muestraUpdate)


@api.delete("/muestras/{muestra_id}")
async def delete_muestra(
    muestra_id: str, _: dict = Depends(require_roles("Administrador"))
):
    target = await db.muestras.find_one({"id": muestra_id}, {"_id": 0})
    if not target:
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    if await db.tarifas.find_one({"muestra_id": muestra_id}, {"_id": 0}):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene tarifas registradas."
        )
    await db.muestras.delete_one({"id": muestra_id})
    return {"ok": True}


# ==================== TARIFAS ====================


@api.get("/tarifas")
async def get_tarifas(
    muestra_id: Optional[str] = None,
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    query = {}
    if muestra_id:
        query["muestra_id"] = muestra_id
    if vigente is not None:
        query["vigente"] = vigente
    return await obtener_pagina(
        db.tarifas, query, {"_id": 0}, [("nombre", 1)], pag, tam
    )


@api.post("/tarifas", response_model=Tarifa)
async def create_tarifa(
    tarifa: TarifaCreate, _: dict = Depends(require_roles("Administrador"))
):
    if not await db.muestras.find_one({"id": tarifa.muestra_id}, {"_id": 0}):
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    existing = await db.tarifas.find_one(
        {"nombre": tarifa.nombre, "precio": tarifa.precio}, {"_id": 0}
    )
    if existing:
        raise HTTPException(
            status_code=400, detail="Tarifa con el mismo precio ya existe."
        )
    while True:
        id = str(uuid.uuid4())
        existing = await db.tarifas.find_one({"id": id}, {"_id": 0})
        if not existing:
            break
    tarifa_dict = tarifa.model_dump()
    tarifa_dict["id"] = id
    await db.tarifas.insert_one(tarifa_dict)
    return Tarifa(**tarifa_dict)


@api.put("/tarifas/{tarifa_id}", response_model=Tarifa)
async def update_tarifa(
    tarifa_id: str,
    tarifa: TarifaCreate,
    _: dict = Depends(require_roles("Administrador")),
):
    update = {}
    if tarifa.nombre is not None:
        update["nombre"] = tarifa.nombre
    if tarifa.precio is not None:
        update["precio"] = tarifa.precio
    if tarifa.nombre_descuento is not None:
        update["nombre_descuento"] = tarifa.nombre_descuento
    if tarifa.monto_descuento is not None:
        update["monto_descuento"] = tarifa.monto_descuento
    if tarifa.vigente is not None:
        update["vigente"] = tarifa.vigente
    if not update:
        raise HTTPException(status_code=400, detail="Sin cambios.")
    res = await db.tarifas.update_one({"id": tarifa_id}, {"$set": update})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Tarifa no encontrada.")
    tarifaUpdate = await db.tarifas.find_one({"id": tarifa_id}, {"_id": 0})
    return Tarifa(**tarifaUpdate)


@api.delete("/tarifas/{tarifa_id}")
async def delete_tarifa(
    tarifa_id: str, _: dict = Depends(require_roles("Administrador"))
):
    target = await db.tarifas.find_one({"id": tarifa_id}, {"_id": 0})
    if not target:
        raise HTTPException(status_code=404, detail="Tarifa no encontrada.")
    if await db.estudios.find_one({"tarifa_id": tarifa_id}, {"_id": 0}):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene estudios registrados."
        )
    await db.tarifas.delete_one({"id": tarifa_id})
    return {"ok": True}


# ==================== CENTROS SALUD ====================


@api.get("/centros-salud")
async def get_centros_salud(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    return await obtener_pagina(
        db.centros_salud, {}, {"_id": 0}, [("nombre", 1)], pag, tam
    )


@api.post("/centros-salud", response_model=CentroSalud)
async def create_centro_salud(
    centro: CentroSaludCreate, _=Depends(require_roles("Administrador"))
):
    existing = await db.centros_salud.find_one({"nombre": centro.nombre}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Centro de salud ya existe.")
    while True:
        id = str(uuid.uuid4())
        existing = await db.centros_salud.find_one({"id": id}, {"_id": 0})
        if not existing:
            break
    centro_dict = centro.model_dump()
    centro_dict["id"] = id
    await db.centros_salud.insert_one(centro_dict)
    return CentroSalud(**centro_dict)


@api.put("/centros-salud/{centro_id}", response_model=CentroSalud)
async def update_centro_salud(
    centro_id: str,
    centro: CentroSaludCreate,
    _: dict = Depends(require_roles("Administrador")),
):
    update = {}
    if centro.nombre is not None:
        update["nombre"] = centro.nombre
    if centro.direccion is not None:
        update["direccion"] = centro.direccion
    if centro.telefono is not None:
        update["telefono"] = centro.telefono
    if centro.email is not None:
        update["email"] = centro.email
    if not update:
        raise HTTPException(status_code=400, detail="Sin cambios.")
    if "nombre" in update:
        existente = await db.centros_salud.find_one(
            {"nombre": update["nombre"]}, {"_id": 0}
        )
        if existente and existente.get("id") != centro_id:
            raise HTTPException(status_code=400, detail="Centro de salud ya existe.")
    res = await db.centros_salud.update_one({"id": centro_id}, {"$set": update})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Centro de salud no encontrado.")
    centroUpdate = await db.centros_salud.find_one({"id": centro_id}, {"_id": 0})
    return CentroSalud(**centroUpdate)


@api.delete("/centros-salud/{centro_id}")
async def delete_centro_salud(
    centro_id: str, _: dict = Depends(require_roles("Administrador"))
):
    target = await db.centros_salud.find_one({"id": centro_id}, {"_id": 0})
    if not target:
        raise HTTPException(status_code=404, detail="Centro de salud no encontrado.")
    if await db.estudios.find_one({"centro_salud_id": centro_id}, {"_id": 0}):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene estudios registrados."
        )
    await db.centros_salud.delete_one({"id": centro_id})
    return {"ok": True}
    # return {"message": "Centro de salud eliminado."}


# ==================== PACIENTES ====================


@api.get("/pacientes")
async def get_pacientes(
    search: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    query = {}
    if search:
        query["$or"] = [
            {"ci": {"$regex": search, "$options": "i"}},
            {"apellido_paterno": {"$regex": search, "$options": "i"}},
            {"apellido_materno": {"$regex": search, "$options": "i"}},
            {"nombres": {"$regex": search, "$options": "i"}},
        ]
    return await obtener_pagina(
        db.pacientes,
        query,
        {"_id": 0},
        [("apellido_paterno", 1), ("apellido_materno", 1), ("nombres", 1)],
        pag,
        tam,
    )


@api.post("/pacientes", response_model=Paciente)
async def create_paciente(
    paciente: PacienteCreate, current_user: dict = Depends(get_current_user)
):
    if current_user["rol"] not in ["Administrador", "Recepcionista"]:
        raise HTTPException(status_code=403, detail="No autorizado.")
    existing = await db.pacientes.find_one({"ci": paciente.ci}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Paciente ya existe.")
    paciente_dict = paciente.model_dump()
    await db.pacientes.insert_one(paciente_dict)
    return Paciente(**paciente_dict)


@api.put("/pacientes/{ci}", response_model=Paciente)
async def update_paciente(
    ci: str, paciente: PacienteCreate, _: dict = Depends(require_roles("Administrador"))
):
    update = {}
    if paciente.apellido_paterno is not None:
        update["apellido_paterno"] = paciente.apellido_paterno
    if paciente.apellido_materno is not None:
        update["apellido_materno"] = paciente.apellido_materno
    if paciente.nombres is not None:
        update["nombres"] = paciente.nombres
    if paciente.sexo is not None:
        update["sexo"] = paciente.sexo
    if paciente.fecha_nacimiento is not None:
        update["fecha_nacimiento"] = paciente.fecha_nacimiento
    if paciente.direccion is not None:
        update["direccion"] = paciente.direccion
    if paciente.telefono is not None:
        update["telefono"] = paciente.telefono
    if not update:
        raise HTTPException(status_code=400, detail="Sin cambios.")
    res = await db.pacientes.update_one({"ci": ci}, {"$set": update})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    pacienteUpdate = await db.pacientes.find_one({"ci": ci}, {"_id": 0})
    return Paciente(**pacienteUpdate)


@api.patch("/pacientes/{ci}/telefono", response_model=Paciente)
async def update_paciente_telefono(
    ci: str, update: PacienteUpdate, current_user: dict = Depends(get_current_user)
):
    result = await db.pacientes.update_one(
        {"ci": ci}, {"$set": {"telefono": update.telefono}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")

    pacienteUpdate = await db.pacientes.find_one({"ci": ci}, {"_id": 0})
    return Paciente(**pacienteUpdate)


@api.delete("/pacientes/{ci}")
async def delete_paciente(ci: str, _: dict = Depends(require_roles("Administrador"))):
    target = await db.pacientes.find_one({"ci": ci}, {"_id": 0})
    if not target:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    if await db.estudios.find_one({"paciente_ci": ci}, {"_id": 0}):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: el paciente tiene estudios."
        )
    await db.pacientes.delete_one({"ci": ci})
    return {"ok": True}
    # return {"message": "Paciente eliminado."}


# ==================== TIPOS FLORA MICROBIANA ====================


@api.get("/tipos-flora")
async def get_tipos_flora(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    query = {}
    if vigente is not None:
        query["vigente"] = vigente
    return await obtener_pagina(
        db.tipos_flora, query, {"_id": 0}, [("tipo", 1)], pag, tam
    )


@api.post("/tipos-flora", response_model=TipoFloraMicrobiana)
async def create_tipo_flora(
    tipo: TipoFloraMicrobianaCreate, _: dict = Depends(require_roles("Administrador"))
):
    existing = await db.tipos_flora.find_one({"tipo": tipo.tipo}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Tipo de Flora ya existe.")
    while True:
        id = str(uuid.uuid4())
        existing = await db.tipos_flora.find_one({"id": id}, {"_id": 0})
        if not existing:
            break
    tipo_dict = tipo.model_dump()
    tipo_dict["id"] = id
    await db.tipos_flora.insert_one(tipo_dict)
    return TipoFloraMicrobiana(**tipo_dict)


@api.put("/tipos-flora/{tipo_id}", response_model=TipoFloraMicrobiana)
async def update_tipo_flora(
    tipo_id: str,
    tipo: TipoFloraMicrobianaCreate,
    _: dict = Depends(require_roles("Administrador")),
):
    update = {}
    if tipo.tipo is not None:
        update["tipo"] = tipo.tipo
    if tipo.vigente is not None:
        update["vigente"] = tipo.vigente
    if not update:
        raise HTTPException(status_code=400, detail="Sin cambios.")
    if "tipo" in update:
        existente = await db.tipos_flora.find_one(
            {"tipo": update["tipo"]}, {"_id": 0}
        )
        if existente and existente.get("id") != tipo_id:
            raise HTTPException(status_code=400, detail="Tipo de Flora ya existe.")
    result = await db.tipos_flora.update_one({"id": tipo_id}, {"$set": update})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Tipo de Flora no encontrada.")

    tipoUpdate = await db.tipos_flora.find_one({"id": tipo_id}, {"_id": 0})
    return TipoFloraMicrobiana(**tipoUpdate)


@api.delete("/tipos-flora/{tipo_id}")
async def delete_tipo_flora(
    tipo_id: str, _: dict = Depends(require_roles("Administrador"))
):
    target = await db.tipos_flora.find_one({"id": tipo_id}, {"_id": 0})
    if not target:
        raise HTTPException(status_code=404, detail="Tipo de Flora no encontrada.")
    if await db.resultados_citologia.find_one(
        {"flora_microbiana_id": tipo_id}, {"_id": 0}
    ):
        raise HTTPException(
            status_code=400,
            detail="No se puede eliminar: está asignada a resultados de citología.",
        )
    await db.tipos_flora.delete_one({"id": tipo_id})
    return {"ok": True}
    # return {"message": "Tipo de Flora eliminada."}


# ==================== DIAGNOSTICOS ====================


@api.get("/diagnosticos")
async def get_diagnosticos(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    query = {}
    if vigente is not None:
        query["vigente"] = vigente
    return await obtener_pagina(
        db.diagnosticos, query, {"_id": 0}, [("diagnostico", 1)], pag, tam
    )


@api.post("/diagnosticos", response_model=Diagnostico)
async def create_diagnostico(
    diagnostico: DiagnosticoCreate, _: dict = Depends(require_roles("Administrador"))
):
    existing = await db.diagnosticos.find_one({"diagnostico": diagnostico.diagnostico})
    if existing:
        raise HTTPException(status_code=400, detail="Diagnóstico ya existe.")
    while True:
        id = str(uuid.uuid4())
        existing = await db.tipos_flora.find_one({"id": id}, {"_id": 0})
        if not existing:
            break
    diag_dict = diagnostico.model_dump()
    diag_dict["id"] = id
    await db.diagnosticos.insert_one(diag_dict)
    return Diagnostico(**diag_dict)


@api.put("/diagnosticos/{diag_id}", response_model=Diagnostico)
async def update_diagnostico(
    diag_id: str,
    diagnostico: DiagnosticoCreate,
    _: dict = Depends(require_roles("Administrador")),
):
    update = {}
    if diagnostico.diagnostico is not None:
        update["diagnostico"] = diagnostico.diagnostico
    if diagnostico.vigente is not None:
        update["vigente"] = diagnostico.vigente
    if not update:
        raise HTTPException(status_code=400, detail="Sin cambios.")
    if "diagnostico" in update:
        existente = await db.diagnosticos.find_one(
            {"diagnostico": update["diagnostico"]}, {"_id": 0}
        )
        if existente and existente.get("id") != diag_id:
            raise HTTPException(status_code=400, detail="Diagnóstico ya existe.")
    result = await db.diagnosticos.update_one({"id": diag_id}, {"$set": update})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Diagnóstico no encontrado.")
    diagUpdate = await db.diagnosticos.find_one({"id": diag_id}, {"_id": 0})
    return Diagnostico(**diagUpdate)


@api.delete("/diagnosticos/{diag_id}")
async def delete_diagnostico(
    diag_id: str, _: dict = Depends(require_roles("Administrador"))
):
    target = await db.diagnosticos.find_one({"id": diag_id}, {"_id": 0})
    if not target:
        raise HTTPException(status_code=404, detail="Diagnóstico no encontrado.")
    await db.diagnosticos.delete_one({"id": diag_id})
    return {"ok": True}
    # return {"message": "Diagnóstico eliminado."}


# ==================== BETHESDA ====================


@api.get("/bethesda")
async def get_bethesda(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    query = {}
    if vigente is not None:
        query["vigente"] = vigente
    return await obtener_pagina(
        db.bethesda, query, {"_id": 0}, [("tipo", 1)], pag, tam
    )


@api.post("/bethesda", response_model=Bethesda)
async def create_bethesda(
    bethesda: BethesdaCreate, _: dict = Depends(require_roles("Administrador"))
):
    existing = await db.bethesda.find_one({"tipo": bethesda.tipo})
    if existing:
        raise HTTPException(status_code=400, detail="Bethesda ya existe.")
    while True:
        id = str(uuid.uuid4())
        existing = await db.bethesda.find_one({"id": id}, {"_id": 0})
        if not existing:
            break
    beth_dict = bethesda.model_dump()
    beth_dict["id"] = id
    await db.bethesda.insert_one(beth_dict)
    return Bethesda(**beth_dict)


@api.put("/bethesda/{beth_id}", response_model=Bethesda)
async def update_bethesda(
    beth_id: str, bethesda: BethesdaCreate, _: dict = Depends(require_roles("Administrador"))
):
    update = {}
    if bethesda.tipo is not None:
        update["tipo"] = bethesda.tipo
    if bethesda.vigente is not None:
        update["vigente"] = bethesda.vigente
    if not update:
        raise HTTPException(status_code=400, detail="Sin cambios.")
    if "tipo" in update:
        existente = await db.bethesda.find_one(
            {"tipo": update["tipo"]}, {"_id": 0}
        )
        if existente and existente.get("id") != beth_id:
            raise HTTPException(status_code=400, detail="Bethesda ya existe.")
    result = await db.bethesda.update_one({"id": beth_id}, {"$set": update})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Bethesda no encontrado.")
    bethUpdate = await db.bethesda.find_one({"id": beth_id}, {"_id": 0})
    return Bethesda(**bethUpdate)    


@api.delete("/bethesda/{beth_id}")
async def delete_bethesda(beth_id: str, _: dict = Depends(require_roles("Administrador"))):    
    target = await db.bethesda.find_one({"id": beth_id}, {"_id": 0})
    if not target:
        raise HTTPException(status_code=404, detail="Diagnóstico no encontrado.")
    await db.bethesda.delete_one({"id": beth_id})
    return {"ok": True}
    # return {"message": "Bethesda eliminado."}    


# ==================== ESTUDIOS ====================


async def generate_estudio_codigo(tipo_estudio: str) -> str:
    if hasattr(db, "generar_codigo_estudio"):
        return await db.generar_codigo_estudio(tipo_estudio)

    year = datetime.now(timezone.utc).year
    prefix = "B" if tipo_estudio == "Biopsia" else "C"

    # Get last number for this type and year
    last_estudio = await db.estudios.find_one(
        {"codigo": {"$regex": f"^{prefix}-.*-{year}$"}},
        {"_id": 0, "codigo": 1},
        sort=[("codigo", -1)],
    )

    if last_estudio:
        last_num = int(last_estudio["codigo"].split("-")[1])
        next_num = last_num + 1
    else:
        next_num = 1

    return f"{prefix}-{next_num:04d}-{year}"


@api.get("/estudios")
async def get_estudios(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    return await obtener_pagina(
        db.estudios,
        {},
        {"_id": 0},
        [("fecha_recepcion", -1), ("codigo", -1)],
        pag,
        tam,
    )


@api.get("/estudios/{codigo}")
async def get_estudio_by_codigo(
    codigo: str, current_user: dict = Depends(get_current_user)
):
    estudio = await db.estudios.find_one({"codigo": codigo}, {"_id": 0})
    if not estudio:
        raise HTTPException(status_code=404, detail="Estudio no encontrado.")
    
    paciente = await db.pacientes.find_one({"ci": estudio["paciente_ci"]}, {"_id": 0})
    if not paciente:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    muestra = await db.muestras.find_one({"id": estudio["muestra_id"]}, {"_id": 0})    
    centro = await db.centros_salud.find_one(
        {"id": estudio["centro_salud_id"]}, {"_id": 0}
    )
    
    resultado = None
    if estudio["tipo_estudio"] == "Biopsia":
        resultado = await db.resultados_biopsia.find_one(
            {"estudio_codigo": codigo}, {"_id": 0}
        )
    else:
        resultado = await db.resultados_citologia.find_one(
            {"estudio_codigo": codigo}, {"_id": 0}
        )    
    return {
        "estudio": estudio,
        "paciente": paciente,
        "muestra": muestra,
        "centro_salud": centro,
        "resultado": resultado,
    }


@api.post("/estudios", response_model=Estudio)
async def create_estudio(
    estudio: EstudioCreate, current_user: dict = Depends(get_current_user)
):
    if current_user["rol"] not in ["Administrador", "Recepcionista"]:
        raise HTTPException(status_code=403, detail="No autorizado.")
    if not await db.pacientes.find_one({"ci": estudio.paciente_ci}, {"_id": 0}):
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    muestra = await db.muestras.find_one({"id": estudio.muestra_id}, {"_id": 0})
    if not muestra:
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    tarifa = await db.tarifas.find_one({"id": estudio.tarifa_id}, {"_id": 0})
    if not tarifa or tarifa.get("muestra_id") != estudio.muestra_id:
        raise HTTPException(status_code=400, detail="La tarifa no corresponde a la muestra.")
    if not await db.centros_salud.find_one(
        {"id": estudio.centro_salud_id}, {"_id": 0}
    ):
        raise HTTPException(status_code=404, detail="Centro de salud no encontrado.")
    if muestra.get("tipo_estudio") != estudio.tipo_estudio:
        raise HTTPException(
            status_code=400, detail="El tipo de estudio no corresponde a la muestra."
        )
    now = datetime.now(timezone.utc)
    codigo = await generate_estudio_codigo(estudio.tipo_estudio)

    estudio_dict = estudio.model_dump()
    estudio_dict["codigo"] = codigo
    estudio_dict["fecha_recepcion"] = now.strftime("%Y-%m-%d")
    estudio_dict["hora_recepcion"] = now.strftime("%H:%M:%S")

    await db.estudios.insert_one(estudio_dict)
    return Estudio(**estudio_dict)


# ==================== RESULTADOS BIOPSIA ====================


@api.post("/resultados/biopsia", response_model=ResultadoBiopsia)
async def create_resultado_biopsia(
    resultado: ResultadoBiopsiaCreate, current_user: dict = Depends(get_current_user)
):
    if current_user["rol"] not in ["Medico", "Administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado.")
    estudio = await db.estudios.find_one(
        {"codigo": resultado.estudio_codigo}, {"_id": 0}
    )
    if not estudio:
        raise HTTPException(status_code=404, detail="Estudio no encontrado.")
    if estudio.get("tipo_estudio") != "Biopsia":
        raise HTTPException(status_code=400, detail="El estudio no es una biopsia.")
    existing = await db.resultados_biopsia.find_one(
        {"estudio_codigo": resultado.estudio_codigo}, {"_id": 0}
    )
    if existing:
        raise HTTPException(status_code=400, detail="Resultado ya existe.")

    now = datetime.now(timezone.utc)
    resultado_dict = resultado.model_dump()
    resultado_dict["fecha_llenado"] = now.strftime("%Y-%m-%d")
    resultado_dict["hora_llenado"] = now.strftime("%H:%M:%S")
    resultado_dict["usuario_id"] = current_user["id"]

    await db.resultados_biopsia.insert_one(resultado_dict)
    return ResultadoBiopsia(**resultado_dict)


@api.put("/resultados/biopsia/{estudio_codigo}", response_model=ResultadoBiopsia)
async def update_resultado_biopsia(
    estudio_codigo: str,
    resultado: ResultadoBiopsiaCreate,
    current_user: dict = Depends(get_current_user),
):
    if current_user["rol"] not in ["Medico", "Administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado.")
    existing = await db.resultados_biopsia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    if existing and existing.get("finalizado"):
        raise HTTPException(
            status_code=400,
            detail="El resultado ya fue finalizado y no puede ser editado.",
        )

    now = datetime.now(timezone.utc)
    resultado_dict = resultado.model_dump()
    resultado_dict["fecha_llenado"] = now.strftime("%Y-%m-%d")
    resultado_dict["hora_llenado"] = now.strftime("%H:%M:%S")
    resultado_dict["usuario_id"] = current_user["id"]

    result = await db.resultados_biopsia.update_one(
        {"estudio_codigo": estudio_codigo}, {"$set": resultado_dict}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")

    resultadoUpdate = await db.resultados_biopsia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    return ResultadoBiopsia(**resultadoUpdate)


@api.put("/resultados/biopsia/{estudio_codigo}/finalizar")
async def finalizar_resultado_biopsia(
    estudio_codigo: str, current_user: dict = Depends(get_current_user)
):
    if current_user["rol"] not in ["Medico", "Administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado.")
    result = await db.resultados_biopsia.update_one(
        {"estudio_codigo": estudio_codigo}, {"$set": {"finalizado": True}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
    resultadoUpdate = await db.resultados_biopsia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    return ResultadoBiopsia(**resultadoUpdate)


# ==================== RESULTADOS CITOLOGIA ====================


@api.post("/resultados/citologia", response_model=ResultadoCitologia)
async def create_resultado_citologia(
    resultado: ResultadoCitologiaCreate, current_user: dict = Depends(get_current_user)
):
    if current_user["rol"] not in ["Medico", "Administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado")    
    estudio = await db.estudios.find_one(
        {"codigo": resultado.estudio_codigo}, {"_id": 0}
    )
    if not estudio:
        raise HTTPException(status_code=404, detail="Estudio no encontrado.")
    if estudio.get("tipo_estudio") != "Citologia":
        raise HTTPException(status_code=400, detail="El estudio no es una citología.")
    if not await db.tipos_flora.find_one(
        {"id": resultado.flora_microbiana_id}, {"_id": 0}
    ):
        raise HTTPException(status_code=404, detail="Tipo de flora no encontrado.")
    existing = await db.resultados_citologia.find_one(
        {"estudio_codigo": resultado.estudio_codigo}, {"_id": 0}
    )
    if existing:
        raise HTTPException(status_code=400, detail="Resultado ya existe")

    now = datetime.now(timezone.utc)
    resultado_dict = resultado.model_dump()
    resultado_dict["fecha_llenado"] = now.strftime("%Y-%m-%d")
    resultado_dict["hora_llenado"] = now.strftime("%H:%M:%S")
    resultado_dict["usuario_id"] = current_user["id"]

    await db.resultados_citologia.insert_one(resultado_dict)
    return ResultadoCitologia(**resultado_dict)


@api.put("/resultados/citologia/{estudio_codigo}", response_model=ResultadoCitologia)
async def update_resultado_citologia(
    estudio_codigo: str,
    resultado: ResultadoCitologiaCreate,
    current_user: dict = Depends(get_current_user),
):
    if current_user["rol"] not in ["Medico", "Administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado")

    existing = await db.resultados_citologia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    if existing and existing.get("finalizado"):
        raise HTTPException(
            status_code=400,
            detail="El resultado ya fue finalizado y no puede ser editado.",
        )

    now = datetime.now(timezone.utc)
    resultado_dict = resultado.model_dump()
    resultado_dict["fecha_llenado"] = now.strftime("%Y-%m-%d")
    resultado_dict["hora_llenado"] = now.strftime("%H:%M:%S")
    resultado_dict["usuario_id"] = current_user["id"]

    result = await db.resultados_citologia.update_one(
        {"estudio_codigo": estudio_codigo}, {"$set": resultado_dict}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")

    resultadoUpdate = await db.resultados_citologia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    return ResultadoCitologia(**resultadoUpdate)


@api.put("/resultados/citologia/{estudio_codigo}/finalizar")
async def finalizar_resultado_citologia(
    estudio_codigo: str, current_user: dict = Depends(get_current_user)
):
    if current_user["rol"] not in ["Medico", "Administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    result = await db.resultados_citologia.update_one(
        {"estudio_codigo": estudio_codigo}, {"$set": {"finalizado": True}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
    resultadoUpdate = await db.resultados_citologia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    return ResultadoCitologia(**resultadoUpdate)


# ==================== REPORTES ESTADISTICA ====================
def _obtener_rango_reporte(
    periodo: str, desde: Optional[str], hasta: Optional[str]
) -> tuple[date, date]:
    if desde and hasta:
        try:
            inicio = date.fromisoformat(desde)
            fin = date.fromisoformat(hasta)
        except ValueError:
            raise HTTPException(
                status_code=400, detail="Las fechas deben tener formato YYYY-MM-DD."
            )
        if fin < inicio:
            raise HTTPException(
                status_code=400,
                detail="La fecha inicial no puede ser posterior a la fecha final.",
            )
        return inicio, fin
    hoy = datetime.now(timezone.utc).date()
    if periodo == "diario":
        return hoy, hoy
    if periodo == "semanal":
        inicio = hoy - timedelta(days=hoy.weekday())
        return inicio, inicio + timedelta(days=6)
    if periodo == "mensual":
        inicio = hoy.replace(day=1)
        if inicio.month == 12:
            siguiente = date(inicio.year + 1, 1, 1)
        else:
            siguiente = date(inicio.year, inicio.month + 1, 1)
        return inicio, siguiente - timedelta(days=1)
    if periodo == "rango":
        raise HTTPException(
            status_code=400, detail="Para el período rango se requieren desde y hasta."
        )
    raise HTTPException(status_code=400, detail="Período inválido.")


@api.get("/reportes/registradores")
async def listar_registradores_reporte(
    current_user: dict = Depends(get_current_user),
):
    if current_user["rol"] not in ["Estadistica", "Administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado.")
    usuarios_biopsia = await db.resultados_biopsia.distinct("usuario_id")
    usuarios_citologia = await db.resultados_citologia.distinct("usuario_id")
    identificadores = list(
        {str(identificador) for identificador in usuarios_biopsia + usuarios_citologia if identificador}
    )
    if not identificadores:
        return []
    cursor = db.usuarios.find(
        {"id": {"$in": identificadores}},
        {"_id": 0, "id": 1, "nombre": 1, "rol": 1},
    ).sort("nombre", 1)
    return [usuario async for usuario in cursor]


@api.get("/reportes")
async def generar_reporte(
    periodo: Literal["diario", "semanal", "mensual", "rango"] = "diario",
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    centro_salud_id: Optional[str] = None,
    tipo_estudio: Optional[Literal["Biopsia", "Citologia"]] = None,
    registrador_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    if current_user["rol"] not in ["Estadistica", "Administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado.")
    inicio, fin = _obtener_rango_reporte(periodo, desde, hasta)
    centro_seleccionado = (
        await db.centros_salud.find_one(
            {"id": centro_salud_id}, {"_id": 0, "nombre": 1}
        )
        if centro_salud_id
        else None
    )
    nombre_centro = (
        centro_seleccionado.get("nombre")
        if centro_seleccionado
        else ("Todos los centros de salud" if not centro_salud_id else centro_salud_id)
    )
    filtro_estudios: dict = {
        "fecha_recepcion": {
            "$gte": inicio.isoformat(),
            "$lte": fin.isoformat(),
        }
    }
    if centro_salud_id:
        filtro_estudios["centro_salud_id"] = centro_salud_id
    if tipo_estudio:
        filtro_estudios["tipo_estudio"] = tipo_estudio
    if registrador_id:
        condiciones_resultado = {"usuario_id": registrador_id}
        codigos_biopsia, codigos_citologia = await asyncio.gather(
            db.resultados_biopsia.distinct(
                "estudio_codigo", condiciones_resultado
            ),
            db.resultados_citologia.distinct(
                "estudio_codigo", condiciones_resultado
            ),
        )
        codigos = codigos_biopsia + codigos_citologia
        if not codigos:
            return _respuesta_reporte_vacia(
                inicio,
                fin,
                centro_salud_id,
                nombre_centro,
                tipo_estudio,
                registrador_id,
            )
        filtro_estudios["codigo"] = {"$in": codigos}

    estudios = await db.estudios.find(
        filtro_estudios, {"_id": 0}
    ).sort([("fecha_recepcion", 1), ("codigo", 1)]).to_list(None)
    codigos_estudios = [estudio["codigo"] for estudio in estudios]
    if not codigos_estudios:
        return _respuesta_reporte_vacia(
            inicio,
            fin,
            centro_salud_id,
            nombre_centro,
            tipo_estudio,
            registrador_id,
        )

    async def cargar_mapa(
        coleccion, campo: str, valores: list, proyeccion: dict
    ):
        unicos = list({str(valor) for valor in valores if valor is not None})
        if not unicos:
            return {}
        registros = await coleccion.find(
            {campo: {"$in": unicos}}, {"_id": 0, **proyeccion}
        ).to_list(None)
        return {str(registro[campo]): registro for registro in registros}

    resultados_biopsia, resultados_citologia = await asyncio.gather(
        db.resultados_biopsia.find(
            {"estudio_codigo": {"$in": codigos_estudios}},
            {"_id": 0, "estudio_codigo": 1, "usuario_id": 1, "finalizado": 1},
        ).to_list(None),
        db.resultados_citologia.find(
            {"estudio_codigo": {"$in": codigos_estudios}},
            {"_id": 0, "estudio_codigo": 1, "usuario_id": 1, "finalizado": 1},
        ).to_list(None),
    )
    resultados_por_codigo = {
        str(resultado["estudio_codigo"]): resultado
        for resultado in resultados_biopsia + resultados_citologia
    }
    pacientes, muestras, tarifas, centros, usuarios = await asyncio.gather(
        cargar_mapa(
            db.pacientes,
            "ci",
            [estudio.get("paciente_ci") for estudio in estudios],
            {
                "ci": 1,
                "apellido_paterno": 1,
                "apellido_materno": 1,
                "nombres": 1,
            },
        ),
        cargar_mapa(
            db.muestras,
            "id",
            [estudio.get("muestra_id") for estudio in estudios],
            {"id": 1, "nombre": 1},
        ),
        cargar_mapa(
            db.tarifas,
            "id",
            [estudio.get("tarifa_id") for estudio in estudios],
            {"id": 1, "precio": 1},
        ),
        cargar_mapa(
            db.centros_salud,
            "id",
            [estudio.get("centro_salud_id") for estudio in estudios],
            {"id": 1, "nombre": 1},
        ),
        cargar_mapa(
            db.usuarios,
            "id",
            [
                resultado.get("usuario_id")
                for resultado in resultados_por_codigo.values()
            ],
            {"id": 1, "nombre": 1},
        ),
    )
    registros = []
    for estudio in estudios:
        paciente = pacientes.get(str(estudio.get("paciente_ci")), {})
        muestra = muestras.get(str(estudio.get("muestra_id")), {})
        tarifa = tarifas.get(str(estudio.get("tarifa_id")), {})
        centro = centros.get(str(estudio.get("centro_salud_id")), {})
        resultado = resultados_por_codigo.get(str(estudio["codigo"]), {})
        usuario = usuarios.get(str(resultado.get("usuario_id")), {})
        cantidad = int(estudio.get("cantidad", 1) or 1)
        precio = float(tarifa.get("precio", 0) or 0)
        nombre_paciente = " ".join(
            parte
            for parte in (
                paciente.get("apellido_paterno"),
                paciente.get("apellido_materno"),
                paciente.get("nombres"),
            )
            if parte
        )
        registros.append(
            {
                "codigo": estudio["codigo"],
                "tipo_estudio": estudio["tipo_estudio"],
                "fecha_recepcion": estudio.get("fecha_recepcion"),
                "paciente": nombre_paciente or "N/A",
                "muestra": muestra.get("nombre") or "N/A",
                "centro_salud": centro.get("nombre") or "N/A",
                "cod_factura_centro": estudio.get("cod_factura_centro", ""),
                "cantidad": cantidad,
                "precio_unitario": precio,
                "total": cantidad * precio,
                "registrador_id": (
                    str(resultado["usuario_id"])
                    if resultado.get("usuario_id") is not None
                    else None
                ),
                "registrador_nombre": usuario.get("nombre"),
                "resultado_finalizado": bool(resultado.get("finalizado", False)),
            }
        )
    citologias = [
        registro for registro in registros if registro["tipo_estudio"] == "Citologia"
    ]
    biopsias = [
        registro for registro in registros if registro["tipo_estudio"] == "Biopsia"
    ]
    return {
        "desde": inicio.isoformat(),
        "hasta": fin.isoformat(),
        "centro_salud_id": centro_salud_id,
        "centro_salud_nombre": nombre_centro,
        "tipo_estudio": tipo_estudio,
        "registrador_id": registrador_id,
        "estudios": registros,
        "citologias": citologias,
        "biopsias": biopsias,
        "totales": _calcular_totales_reporte(registros),
    }


def _calcular_totales_reporte(registros: list[dict]) -> dict:
    citologias = [registro for registro in registros if registro["tipo_estudio"] == "Citologia"]
    biopsias = [registro for registro in registros if registro["tipo_estudio"] == "Biopsia"]
    return {
        "estudios": len(registros),
        "citologias": len(citologias),
        "biopsias": len(biopsias),
        "cantidad": sum(registro["cantidad"] for registro in registros),
        "monto": round(sum(registro["total"] for registro in registros), 2),
        "monto_citologias": round(
            sum(registro["total"] for registro in citologias), 2
        ),
        "monto_biopsias": round(sum(registro["total"] for registro in biopsias), 2),
    }


def _respuesta_reporte_vacia(
    inicio: date,
    fin: date,
    centro_salud_id: Optional[str],
    centro_salud_nombre: str,
    tipo_estudio: Optional[str],
    registrador_id: Optional[str],
) -> dict:
    return {
        "desde": inicio.isoformat(),
        "hasta": fin.isoformat(),
        "centro_salud_id": centro_salud_id,
        "centro_salud_nombre": centro_salud_nombre,
        "tipo_estudio": tipo_estudio,
        "registrador_id": registrador_id,
        "estudios": [],
        "citologias": [],
        "biopsias": [],
        "totales": _calcular_totales_reporte([]),
    }


@api.get("/reportes/estadistica")
async def reporte_estadistica(
    filtro: str,
    centro_salud_codigo: str,
    fecha: str = None,
    mes: int = None,
    anio: int = None,
    fecha_inicio: str = None,
    fecha_fin: str = None,
    current_user: dict = Depends(get_current_user),
):
    if current_user["rol"] not in ["Estadistica", "Administrador"]:
        raise HTTPException(status_code=403, detail="No autorizado")

    query = {"centro_salud_id": centro_salud_codigo}

    if filtro == "hoy":
        hoy = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        query["fecha_recepcion"] = hoy
    elif filtro == "dia" and fecha:
        query["fecha_recepcion"] = fecha
    elif filtro == "mes" and mes and anio:
        mes_str = f"{anio}-{str(mes).zfill(2)}"
        query["fecha_recepcion"] = {"$regex": f"^{mes_str}"}
    elif filtro == "rango" and fecha_inicio and fecha_fin:
        query["fecha_recepcion"] = {"$gte": fecha_inicio, "$lte": fecha_fin}
    else:
        raise HTTPException(status_code=400, detail="Filtro invalido")

    estudios = await db.estudios.find(query, {"_id": 0}).to_list(1000)

    citologias = []
    biopsias = []

    for est in estudios:
        paciente = await db.pacientes.find_one({"ci": est["paciente_ci"]}, {"_id": 0})
        muestra = await db.muestras.find_one(
            {"id": est["muestra_id"]}, {"_id": 0}
        )
        tarifa = await db.tarifas.find_one({"id": est["tarifa_id"]}, {"_id": 0})

        cantidad_val = est.get("cantidad", 1)
        precio_unitario = tarifa["precio"] if tarifa else 0
        total = cantidad_val * precio_unitario

        item = {
            "codigo": est["codigo"],
            "fecha": est["fecha_recepcion"],
            "paciente": (
                f"{paciente['apellido_paterno']} {paciente['apellido_materno']} {paciente['nombres']}"
                if paciente
                else "N/A"
            ),
            "muestra": muestra["nombre"] if muestra else "N/A",
            "cod_centro_salud": est.get("cod_factura_centro", ""),
            "cantidad": cantidad_val,
            "precio": precio_unitario,
            "total": total,
        }

        if est["tipo_estudio"] == "Citologia":
            citologias.append(item)
        else:
            biopsias.append(item)

    centro = await db.centros_salud.find_one(
        {"id": centro_salud_codigo}, {"_id": 0}
    )

    return {
        "centro_salud": centro["nombre"] if centro else centro_salud_codigo,
        "citologias": citologias,
        "biopsias": biopsias,
        "total_citologias": sum(c["total"] for c in citologias),
        "total_biopsias": sum(b["total"] for b in biopsias),
    }


# ==================== INIT ADMIN USER ====================


@app.on_event("startup")
async def create_admin_user():
    if hasattr(db, "validar_esquema"):
        await db.validar_esquema()
    else:
        await db.usuarios.create_index([("email", 1)], name="ix_usuarios_email")
        await db.usuarios.create_index([("cu", 1)], name="ix_usuarios_cu")
        await db.tipos_muestras.create_index([("nombre", 1)], name="ix_tipos_muestras_nombre")
        await db.muestras.create_index(
            [("tipo_muestra_id", 1), ("nombre", 1)],
            name="ix_muestras_tipo_nombre",
        )
        await db.tarifas.create_index(
            [("muestra_id", 1), ("vigente", 1)],
            name="ix_tarifas_muestra_vigente",
        )
        await db.centros_salud.create_index([("nombre", 1)], name="ix_centros_nombre")
        await db.pacientes.create_index([("ci", 1)], name="ix_pacientes_ci")
        await db.pacientes.create_index(
            [("apellido_paterno", 1), ("apellido_materno", 1), ("nombres", 1)],
            name="ix_pacientes_nombre",
        )
        await db.tipos_flora.create_index(
            [("tipo", 1), ("vigente", 1)], name="ix_tipos_flora_vigente"
        )
        await db.diagnosticos.create_index(
            [("diagnostico", 1), ("vigente", 1)],
            name="ix_diagnosticos_vigente",
        )
        await db.bethesda.create_index(
            [("tipo", 1), ("vigente", 1)], name="ix_bethesda_vigente"
        )
        await db.estudios.create_index([("codigo", 1)], name="ix_estudios_codigo")
        await db.estudios.create_index(
            [("centro_salud_id", 1), ("fecha_recepcion", 1), ("tipo_estudio", 1)],
            name="ix_estudios_centro_fecha_tipo",
        )
        await db.resultados_biopsia.create_index(
            [("estudio_codigo", 1)], name="ix_biopsia_estudio"
        )
        await db.resultados_citologia.create_index(
            [("estudio_codigo", 1)], name="ix_citologia_estudio"
        )
    # Create default admin user if none exists
    admin = await db.usuarios.find_one({"email": ADMIN_EMAIL.lower()})
    if admin is None:
        await db.usuarios.insert_one(
            {
                "id": str(uuid.uuid4()),
                "email": ADMIN_EMAIL.lower(),
                "nombre": ADMIN_NAME,
                "rol": "Administrador",
                "password_hash": hash_password(ADMIN_PASSWORD),
                "created_at": iso(datetime.now(timezone.utc)),
            }
        )
        logger.info(f"Seeded admin: {ADMIN_EMAIL}")
    else:
        if not verify_password(ADMIN_PASSWORD, admin["password_hash"]):
            await db.usuarios.update_one(
                {"email": ADMIN_EMAIL.lower()},
                {"$set": {"password_hash": hash_password(ADMIN_PASSWORD)}},
            )
            logger.info("Updated admin password to match .env")


app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def catch_exceptions_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as exc:
        # Esto atrapará CUALQUIER error interno y obligará a enviar los headers de CORS
        print(f"❌ ERROR CRÍTICO DETECTADO: {str(exc)}")

        # Obtenemos el origen de la petición del frontend
        origin = request.headers.get("origin", "*")

        return JSONResponse(
            status_code=500,
            content={"detail": f"Error interno en el servidor: {str(exc)}"},
            headers={
                "Access-Control-Allow-Origin": origin,
                "Access-Control-Allow-Credentials": "true",
            },
        )


logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
