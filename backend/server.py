"""Backend de Patología para MongoDB."""

import asyncio
import logging
import os
import uuid
from datetime import date, datetime, timedelta, timezone
from ipaddress import ip_address, ip_network
from pathlib import Path
from typing import List, Literal, Optional

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR.parent / ".env")
load_dotenv(ROOT_DIR / ".env")

# ----------------------------- CONFIG -----------------------------
DB_NAME = os.getenv("DB_NAME", "patologia_db")
JWT_SECRET_KEY = os.environ["JWT_SECRET"]
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRES_MIN = 60 * 8
ADMIN_EMAIL = os.environ["ADMIN_EMAIL"].lower().strip()
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
ADMIN_NAME = os.environ["ADMIN_NAME"]

# ----------------------------- DB -----------------------------
MONGO_URL = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

# ----------------------------- APP -----------------------------
app = FastAPI()
api = APIRouter(prefix="/api")
security = HTTPBearer()
logger = logging.getLogger(__name__)


# ----------------------------- MODELOS -----------------------------
class UserPublic(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    email: EmailStr
    nombre: str
    cargo: str = ""
    rol: Literal["Administrador", "Recepcionista", "Medico", "Estadistica"]
    created_at: Optional[str] = None
    cu: Optional[str] = None


class UserCreate(BaseModel):
    email: EmailStr
    nombre: str
    cargo: str = Field(default="", max_length=200)
    password: str = Field(min_length=4)
    rol: Literal["Administrador", "Recepcionista", "Medico", "Estadistica"]
    cu: Optional[str] = Field(default=None, max_length=128)


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    nombre: Optional[str] = None
    cargo: Optional[str] = Field(default=None, max_length=200)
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
    sexo: str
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
    codigo: str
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
    finalizado_por_nombre: Optional[str] = None
    finalizado_por_cargo: Optional[str] = None
    fecha_finalizacion: Optional[str] = None


class ResultadoCitologiaBase(BaseModel):
    estudio_codigo: str
    resultado_muestra: str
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
    finalizado_por_nombre: Optional[str] = None
    finalizado_por_cargo: Optional[str] = None
    fecha_finalizacion: Optional[str] = None


# ----------------------------- UTILIDADES -----------------------------
def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_password(password: str, hash_guardado: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hash_guardado.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def paginar(elementos: list, total: int, pag: int, tam: int) -> dict:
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
    elementos = await cursor.skip((pag - 1) * tam).limit(tam).to_list(tam)
    return paginar(elementos, total, pag, tam)


def usuario_publico(usuario: dict) -> UserPublic:
    return UserPublic(
        id=str(usuario["id"]),
        email=usuario["email"],
        nombre=usuario["nombre"],
        cargo=usuario.get("cargo") or "",
        rol=usuario["rol"],
        created_at=usuario.get("created_at"),
        cu=usuario.get("cu"),
    )


def crear_token(
    usuario_id: str,
    email: str,
    rol: str,
    metodo_autenticacion: Optional[str] = None,
) -> str:
    carga = {
        "sub": usuario_id,
        "email": email,
        "rol": rol,
        "exp": datetime.now(timezone.utc)
        + timedelta(minutes=ACCESS_TOKEN_EXPIRES_MIN),
        "type": "access",
    }
    if metodo_autenticacion:
        carga["auth_method"] = metodo_autenticacion
    return jwt.encode(carga, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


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
    if (segundos_actuales - hu) % 86400 > 60:
        raise HTTPException(
            status_code=401, detail="El enlace institucional expiró."
        )


async def obtener_usuario_actual(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    try:
        carga = jwt.decode(
            credentials.credentials, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM]
        )
        usuario_id = carga.get("sub")
        if not usuario_id:
            raise HTTPException(status_code=401, detail="Token inválido.")
    except InvalidTokenError as error:
        raise HTTPException(status_code=401, detail="Token inválido.") from error

    usuario = await db.usuarios.find_one({"id": usuario_id}, {"_id": 0})
    if not usuario:
        raise HTTPException(status_code=401, detail="Usuario no encontrado.")
    return usuario


def requerir_roles(*roles_permitidos: str):
    async def dependencia(usuario: dict = Depends(obtener_usuario_actual)) -> dict:
        if usuario.get("rol") not in roles_permitidos:
            raise HTTPException(
                status_code=403, detail="Sin permisos para esta acción."
            )
        return usuario

    return dependencia


# ----------------------------- RAÍZ -----------------------------
@api.get("/")
async def raiz():
    return {"mensaje": "API Sistema de Patología"}


# ----------------------------- AUTENTICACIÓN -----------------------------
@api.post("/auth/login", response_model=LoginResponse, status_code=status.HTTP_200_OK)
async def iniciar_sesion(datos: LoginRequest, respuesta: Response):
    email = datos.email.lower().strip()
    usuario = await db.usuarios.find_one({"email": email}, {"_id": 0})
    if not usuario or not verificar_password(datos.password, usuario["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas.",
        )
    token = crear_token(usuario["id"], usuario["email"], usuario["rol"])
    respuesta.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=ACCESS_TOKEN_EXPIRES_MIN * 60,
        path="/",
    )
    return {"token": token, "usuario": usuario_publico(usuario)}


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
    usuario = await db.usuarios.find_one({"cu": cu}, {"_id": 0, "password_hash": 0})
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso institucional inválido.",
        )
    token = crear_token(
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
    return {"token": token, "usuario": usuario_publico(usuario)}


@api.post("/auth/logout")
async def cerrar_sesion(respuesta: Response):
    respuesta.delete_cookie("access_token", path="/")
    return {"ok": True}


@api.get("/auth/me", response_model=UserPublic)
async def usuario_actual(usuario: dict = Depends(obtener_usuario_actual)):
    return usuario_publico(usuario)


# ----------------------------- USUARIOS -----------------------------
@api.get("/usuarios")
async def listar_usuarios(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(requerir_roles("Administrador")),
):
    pagina = await obtener_pagina(
        db.usuarios,
        {},
        {"_id": 0, "password_hash": 0},
        [("created_at", -1)],
        pag,
        tam,
    )
    pagina["items"] = [usuario_publico(u) for u in pagina["items"]]
    return pagina


@api.get("/usuarios/list")
async def listar_usuarios_minimo(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    return await obtener_pagina(
        db.usuarios,
        {},
        {"_id": 0, "id": 1, "nombre": 1, "rol": 1},
        [("nombre", 1)],
        pag,
        tam,
    )


@api.post("/usuarios", response_model=UserPublic, status_code=201)
async def crear_usuario(
    usuario: UserCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    email = usuario.email.lower().strip()
    cu = usuario.cu.strip() if usuario.cu else None
    if await db.usuarios.find_one({"email": email}, {"_id": 0}):
        raise HTTPException(status_code=400, detail="El email ya está registrado.")
    if cu and await db.usuarios.find_one({"cu": cu}, {"_id": 0}):
        raise HTTPException(status_code=400, detail="El C.U. ya está registrado.")

    doc = {
        "id": str(uuid.uuid4()),
        "email": email,
        "nombre": usuario.nombre,
        "cargo": usuario.cargo.strip(),
        "rol": usuario.rol,
        "password_hash": hash_password(usuario.password),
        "created_at": iso(datetime.now(timezone.utc)),
        "cu": cu,
    }
    await db.usuarios.insert_one(doc)
    return usuario_publico(doc)


@api.put("/usuarios/{user_id}", response_model=UserPublic)
async def actualizar_usuario(
    user_id: str,
    usuario: UserUpdate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    cambios = {}
    if usuario.email is not None:
        email = usuario.email.lower().strip()
        existente = await db.usuarios.find_one({"email": email}, {"_id": 0})
        if existente and existente.get("id") != user_id:
            raise HTTPException(status_code=400, detail="El email ya está registrado.")
        cambios["email"] = email
    if usuario.nombre is not None:
        cambios["nombre"] = usuario.nombre
    if usuario.cargo is not None:
        cambios["cargo"] = usuario.cargo.strip()
    if usuario.rol is not None:
        cambios["rol"] = usuario.rol
    if usuario.cu is not None:
        cu = usuario.cu.strip() or None
        if cu:
            existente = await db.usuarios.find_one({"cu": cu}, {"_id": 0})
            if existente and existente.get("id") != user_id:
                raise HTTPException(status_code=400, detail="El C.U. ya está registrado.")
        cambios["cu"] = cu
    if usuario.password:
        cambios["password_hash"] = hash_password(usuario.password)
    if not cambios:
        raise HTTPException(status_code=400, detail="Sin cambios.")

    res = await db.usuarios.update_one({"id": user_id}, {"$set": cambios})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    actualizado = await db.usuarios.find_one(
        {"id": user_id}, {"_id": 0, "password_hash": 0}
    )
    return usuario_publico(actualizado)


@api.delete("/usuarios/{user_id}")
async def eliminar_usuario(
    user_id: str, actual: dict = Depends(requerir_roles("Administrador"))
):
    if user_id == actual["id"]:
        raise HTTPException(
            status_code=400, detail="No puedes eliminar tu propio usuario."
        )
    objetivo = await db.usuarios.find_one({"id": user_id}, {"_id": 0})
    if not objetivo:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    if objetivo.get("email") == ADMIN_EMAIL:
        raise HTTPException(
            status_code=400, detail="No puedes eliminar el admin principal."
        )
    if await db.resultados_biopsia.find_one(
        {"usuario_id": user_id}, {"_id": 0}
    ) or await db.resultados_citologia.find_one({"usuario_id": user_id}, {"_id": 0}):
        raise HTTPException(
            status_code=400,
            detail="No se puede eliminar: el usuario registró resultados médicos.",
        )
    await db.usuarios.delete_one({"id": user_id})
    return {"ok": True}


# ----------------------------- TIPOS DE MUESTRAS -----------------------------
@api.get("/tipos-muestras")
async def listar_tipos_muestras(
    q: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    filtro = {"nombre": {"$regex": q, "$options": "i"}} if q else {}
    return await obtener_pagina(
        db.tipos_muestras, filtro, {"_id": 0}, [("nombre", 1)], pag, tam
    )


@api.post("/tipos-muestras", response_model=TipoMuestra)
async def crear_tipo_muestra(
    tipo: TipoMuestraCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    if await db.tipos_muestras.find_one({"nombre": tipo.nombre}, {"_id": 0}):
        raise HTTPException(status_code=400, detail="Tipo de muestra ya existe.")
    doc = {**tipo.model_dump(), "id": str(uuid.uuid4())}
    await db.tipos_muestras.insert_one(doc)
    return TipoMuestra(**doc)


@api.put("/tipos-muestras/{tipo_id}", response_model=TipoMuestra)
async def actualizar_tipo_muestra(
    tipo_id: str,
    tipo: TipoMuestraCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    existente = await db.tipos_muestras.find_one({"nombre": tipo.nombre}, {"_id": 0})
    if existente and existente.get("id") != tipo_id:
        raise HTTPException(status_code=400, detail="Tipo de muestra ya existe.")
    res = await db.tipos_muestras.update_one(
        {"id": tipo_id}, {"$set": {"numero": tipo.numero, "nombre": tipo.nombre}}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Tipo de muestra no encontrado.")
    actualizado = await db.tipos_muestras.find_one({"id": tipo_id}, {"_id": 0})
    return TipoMuestra(**actualizado)


@api.delete("/tipos-muestras/{tipo_id}")
async def eliminar_tipo_muestra(
    tipo_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await db.tipos_muestras.find_one({"id": tipo_id}, {"_id": 0}):
        raise HTTPException(status_code=404, detail="Tipo de muestra no encontrado.")
    if await db.muestras.find_one({"tipo_muestra_id": tipo_id}, {"_id": 0}):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene muestras registradas."
        )
    await db.tipos_muestras.delete_one({"id": tipo_id})
    return {"ok": True}


# ----------------------------- MUESTRAS -----------------------------
@api.get("/muestras")
async def listar_muestras(
    tipo_muestra_id: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    filtro = {"tipo_muestra_id": tipo_muestra_id} if tipo_muestra_id else {}
    return await obtener_pagina(
        db.muestras, filtro, {"_id": 0}, [("nombre", 1)], pag, tam
    )


@api.post("/muestras", response_model=Muestra)
async def crear_muestra(
    muestra: MuestraCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await db.tipos_muestras.find_one(
        {"id": muestra.tipo_muestra_id}, {"_id": 0}
    ):
        raise HTTPException(status_code=404, detail="Tipo de muestra no encontrado.")
    if await db.muestras.find_one({"nombre": muestra.nombre}, {"_id": 0}):
        raise HTTPException(status_code=400, detail="Muestra ya existe.")
    doc = {**muestra.model_dump(), "id": str(uuid.uuid4())}
    await db.muestras.insert_one(doc)
    return Muestra(**doc)


@api.put("/muestras/{muestra_id}", response_model=Muestra)
async def actualizar_muestra(
    muestra_id: str,
    muestra: MuestraCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    existente = await db.muestras.find_one({"nombre": muestra.nombre}, {"_id": 0})
    if existente and existente.get("id") != muestra_id:
        raise HTTPException(status_code=400, detail="Muestra ya existe.")
    res = await db.muestras.update_one(
        {"id": muestra_id},
        {"$set": {"numero": muestra.numero, "nombre": muestra.nombre}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    actualizado = await db.muestras.find_one({"id": muestra_id}, {"_id": 0})
    return Muestra(**actualizado)


@api.delete("/muestras/{muestra_id}")
async def eliminar_muestra(
    muestra_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await db.muestras.find_one({"id": muestra_id}, {"_id": 0}):
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    if await db.tarifas.find_one({"muestra_id": muestra_id}, {"_id": 0}):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene tarifas registradas."
        )
    await db.muestras.delete_one({"id": muestra_id})
    return {"ok": True}


# ----------------------------- TARIFAS -----------------------------
@api.get("/tarifas")
async def listar_tarifas(
    muestra_id: Optional[str] = None,
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    filtro = {}
    if muestra_id:
        filtro["muestra_id"] = muestra_id
    if vigente is not None:
        filtro["vigente"] = vigente
    return await obtener_pagina(
        db.tarifas, filtro, {"_id": 0}, [("nombre", 1)], pag, tam
    )


@api.post("/tarifas", response_model=Tarifa)
async def crear_tarifa(
    tarifa: TarifaCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await db.muestras.find_one({"id": tarifa.muestra_id}, {"_id": 0}):
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    if await db.tarifas.find_one(
        {"nombre": tarifa.nombre, "precio": tarifa.precio}, {"_id": 0}
    ):
        raise HTTPException(
            status_code=400, detail="Tarifa con el mismo precio ya existe."
        )
    doc = {**tarifa.model_dump(), "id": str(uuid.uuid4())}
    await db.tarifas.insert_one(doc)
    return Tarifa(**doc)


@api.put("/tarifas/{tarifa_id}", response_model=Tarifa)
async def actualizar_tarifa(
    tarifa_id: str,
    tarifa: TarifaCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    existente = await db.tarifas.find_one(
        {"nombre": tarifa.nombre, "precio": tarifa.precio}, {"_id": 0}
    )
    if existente and existente.get("id") != tarifa_id:
        raise HTTPException(
            status_code=400, detail="Tarifa con el mismo precio ya existe."
        )
    cambios = {
        "nombre": tarifa.nombre,
        "precio": tarifa.precio,
        "nombre_descuento": tarifa.nombre_descuento,
        "monto_descuento": tarifa.monto_descuento,
        "vigente": tarifa.vigente,
    }
    res = await db.tarifas.update_one({"id": tarifa_id}, {"$set": cambios})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Tarifa no encontrada.")
    actualizado = await db.tarifas.find_one({"id": tarifa_id}, {"_id": 0})
    return Tarifa(**actualizado)


@api.delete("/tarifas/{tarifa_id}")
async def eliminar_tarifa(
    tarifa_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await db.tarifas.find_one({"id": tarifa_id}, {"_id": 0}):
        raise HTTPException(status_code=404, detail="Tarifa no encontrada.")
    if await db.estudios.find_one({"tarifa_id": tarifa_id}, {"_id": 0}):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene estudios registrados."
        )
    await db.tarifas.delete_one({"id": tarifa_id})
    return {"ok": True}


# ----------------------------- CENTROS DE SALUD -----------------------------
@api.get("/centros-salud")
async def listar_centros_salud(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    return await obtener_pagina(
        db.centros_salud, {}, {"_id": 0}, [("nombre", 1)], pag, tam
    )


@api.post("/centros-salud", response_model=CentroSalud)
async def crear_centro_salud(
    centro: CentroSaludCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    if await db.centros_salud.find_one({"nombre": centro.nombre}, {"_id": 0}):
        raise HTTPException(status_code=400, detail="Centro de salud ya existe.")
    doc = {**centro.model_dump(), "id": str(uuid.uuid4())}
    await db.centros_salud.insert_one(doc)
    return CentroSalud(**doc)


@api.put("/centros-salud/{centro_id}", response_model=CentroSalud)
async def actualizar_centro_salud(
    centro_id: str,
    centro: CentroSaludCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    existente = await db.centros_salud.find_one({"nombre": centro.nombre}, {"_id": 0})
    if existente and existente.get("id") != centro_id:
        raise HTTPException(status_code=400, detail="Centro de salud ya existe.")
    res = await db.centros_salud.update_one(
        {"id": centro_id}, {"$set": centro.model_dump()}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Centro de salud no encontrado.")
    actualizado = await db.centros_salud.find_one({"id": centro_id}, {"_id": 0})
    return CentroSalud(**actualizado)


@api.delete("/centros-salud/{centro_id}")
async def eliminar_centro_salud(
    centro_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await db.centros_salud.find_one({"id": centro_id}, {"_id": 0}):
        raise HTTPException(status_code=404, detail="Centro de salud no encontrado.")
    if await db.estudios.find_one({"centro_salud_id": centro_id}, {"_id": 0}):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene estudios registrados."
        )
    await db.centros_salud.delete_one({"id": centro_id})
    return {"ok": True}


# ----------------------------- PACIENTES -----------------------------
@api.get("/pacientes")
async def listar_pacientes(
    search: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    filtro = {}
    if search:
        filtro["$or"] = [
            {"ci": {"$regex": search, "$options": "i"}},
            {"apellido_paterno": {"$regex": search, "$options": "i"}},
            {"apellido_materno": {"$regex": search, "$options": "i"}},
            {"nombres": {"$regex": search, "$options": "i"}},
        ]
    return await obtener_pagina(
        db.pacientes,
        filtro,
        {"_id": 0},
        [("apellido_paterno", 1), ("apellido_materno", 1), ("nombres", 1)],
        pag,
        tam,
    )


@api.post("/pacientes", response_model=Paciente)
async def crear_paciente(
    paciente: PacienteCreate,
    _: dict = Depends(requerir_roles("Administrador", "Recepcionista")),
):
    if await db.pacientes.find_one({"ci": paciente.ci}, {"_id": 0}):
        raise HTTPException(status_code=400, detail="Paciente ya existe.")
    doc = paciente.model_dump()
    await db.pacientes.insert_one(doc)
    return Paciente(**doc)


@api.put("/pacientes/{ci}", response_model=Paciente)
async def actualizar_paciente(
    ci: str,
    paciente: PacienteCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    cambios = paciente.model_dump()
    cambios.pop("ci", None)
    res = await db.pacientes.update_one({"ci": ci}, {"$set": cambios})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    actualizado = await db.pacientes.find_one({"ci": ci}, {"_id": 0})
    return Paciente(**actualizado)


@api.patch("/pacientes/{ci}/telefono", response_model=Paciente)
async def actualizar_telefono_paciente(
    ci: str,
    datos: PacienteUpdate,
    _: dict = Depends(obtener_usuario_actual),
):
    res = await db.pacientes.update_one(
        {"ci": ci}, {"$set": {"telefono": datos.telefono}}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    actualizado = await db.pacientes.find_one({"ci": ci}, {"_id": 0})
    return Paciente(**actualizado)


@api.delete("/pacientes/{ci}")
async def eliminar_paciente(
    ci: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await db.pacientes.find_one({"ci": ci}, {"_id": 0}):
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    if await db.estudios.find_one({"paciente_ci": ci}, {"_id": 0}):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: el paciente tiene estudios."
        )
    await db.pacientes.delete_one({"ci": ci})
    return {"ok": True}


# ----------------------------- TIPOS FLORA MICROBIANA -----------------------------
@api.get("/tipos-flora")
async def listar_tipos_flora(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    filtro = {"vigente": vigente} if vigente is not None else {}
    return await obtener_pagina(
        db.tipos_flora, filtro, {"_id": 0}, [("tipo", 1)], pag, tam
    )


@api.post("/tipos-flora", response_model=TipoFloraMicrobiana)
async def crear_tipo_flora(
    tipo: TipoFloraMicrobianaCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    if await db.tipos_flora.find_one({"tipo": tipo.tipo}, {"_id": 0}):
        raise HTTPException(status_code=400, detail="Tipo de Flora ya existe.")
    doc = {**tipo.model_dump(), "id": str(uuid.uuid4())}
    await db.tipos_flora.insert_one(doc)
    return TipoFloraMicrobiana(**doc)


@api.put("/tipos-flora/{tipo_id}", response_model=TipoFloraMicrobiana)
async def actualizar_tipo_flora(
    tipo_id: str,
    tipo: TipoFloraMicrobianaCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    existente = await db.tipos_flora.find_one({"tipo": tipo.tipo}, {"_id": 0})
    if existente and existente.get("id") != tipo_id:
        raise HTTPException(status_code=400, detail="Tipo de Flora ya existe.")
    res = await db.tipos_flora.update_one(
        {"id": tipo_id}, {"$set": tipo.model_dump()}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Tipo de Flora no encontrada.")
    actualizado = await db.tipos_flora.find_one({"id": tipo_id}, {"_id": 0})
    return TipoFloraMicrobiana(**actualizado)


@api.delete("/tipos-flora/{tipo_id}")
async def eliminar_tipo_flora(
    tipo_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await db.tipos_flora.find_one({"id": tipo_id}, {"_id": 0}):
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


# ----------------------------- DIAGNÓSTICOS -----------------------------
@api.get("/diagnosticos")
async def listar_diagnosticos(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    filtro = {"vigente": vigente} if vigente is not None else {}
    return await obtener_pagina(
        db.diagnosticos, filtro, {"_id": 0}, [("diagnostico", 1)], pag, tam
    )


@api.post("/diagnosticos", response_model=Diagnostico)
async def crear_diagnostico(
    diagnostico: DiagnosticoCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    if await db.diagnosticos.find_one(
        {"diagnostico": diagnostico.diagnostico}, {"_id": 0}
    ):
        raise HTTPException(status_code=400, detail="Diagnóstico ya existe.")
    doc = {**diagnostico.model_dump(), "id": str(uuid.uuid4())}
    await db.diagnosticos.insert_one(doc)
    return Diagnostico(**doc)


@api.put("/diagnosticos/{diag_id}", response_model=Diagnostico)
async def actualizar_diagnostico(
    diag_id: str,
    diagnostico: DiagnosticoCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    existente = await db.diagnosticos.find_one(
        {"diagnostico": diagnostico.diagnostico}, {"_id": 0}
    )
    if existente and existente.get("id") != diag_id:
        raise HTTPException(status_code=400, detail="Diagnóstico ya existe.")
    res = await db.diagnosticos.update_one(
        {"id": diag_id}, {"$set": diagnostico.model_dump()}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Diagnóstico no encontrado.")
    actualizado = await db.diagnosticos.find_one({"id": diag_id}, {"_id": 0})
    return Diagnostico(**actualizado)


@api.delete("/diagnosticos/{diag_id}")
async def eliminar_diagnostico(
    diag_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await db.diagnosticos.find_one({"id": diag_id}, {"_id": 0}):
        raise HTTPException(status_code=404, detail="Diagnóstico no encontrado.")
    await db.diagnosticos.delete_one({"id": diag_id})
    return {"ok": True}


# ----------------------------- BETHESDA -----------------------------
@api.get("/bethesda")
async def listar_bethesda(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    filtro = {"vigente": vigente} if vigente is not None else {}
    return await obtener_pagina(
        db.bethesda, filtro, {"_id": 0}, [("tipo", 1)], pag, tam
    )


@api.post("/bethesda", response_model=Bethesda)
async def crear_bethesda(
    bethesda: BethesdaCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    if await db.bethesda.find_one({"tipo": bethesda.tipo}, {"_id": 0}):
        raise HTTPException(status_code=400, detail="Bethesda ya existe.")
    doc = {**bethesda.model_dump(), "id": str(uuid.uuid4())}
    await db.bethesda.insert_one(doc)
    return Bethesda(**doc)


@api.put("/bethesda/{beth_id}", response_model=Bethesda)
async def actualizar_bethesda(
    beth_id: str,
    bethesda: BethesdaCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    existente = await db.bethesda.find_one({"tipo": bethesda.tipo}, {"_id": 0})
    if existente and existente.get("id") != beth_id:
        raise HTTPException(status_code=400, detail="Bethesda ya existe.")
    res = await db.bethesda.update_one(
        {"id": beth_id}, {"$set": bethesda.model_dump()}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Bethesda no encontrado.")
    actualizado = await db.bethesda.find_one({"id": beth_id}, {"_id": 0})
    return Bethesda(**actualizado)


@api.delete("/bethesda/{beth_id}")
async def eliminar_bethesda(
    beth_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await db.bethesda.find_one({"id": beth_id}, {"_id": 0}):
        raise HTTPException(status_code=404, detail="Bethesda no encontrado.")
    await db.bethesda.delete_one({"id": beth_id})
    return {"ok": True}


# ----------------------------- ESTUDIOS -----------------------------
async def generar_codigo_estudio(tipo_estudio: str) -> str:
    anio = datetime.now(timezone.utc).year
    prefijo = "B" if tipo_estudio == "Biopsia" else "C"
    ultimo = await db.estudios.find_one(
        {"codigo": {"$regex": f"^{prefijo}-.*-{anio}$"}},
        {"_id": 0, "codigo": 1},
        sort=[("codigo", -1)],
    )
    siguiente = int(ultimo["codigo"].split("-")[1]) + 1 if ultimo else 1
    return f"{prefijo}-{siguiente:04d}-{anio}"


@api.get("/estudios")
async def listar_estudios(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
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
async def obtener_estudio(
    codigo: str, _: dict = Depends(obtener_usuario_actual)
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
    coleccion_resultado = (
        db.resultados_biopsia
        if estudio["tipo_estudio"] == "Biopsia"
        else db.resultados_citologia
    )
    resultado = await coleccion_resultado.find_one(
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
async def crear_estudio(
    estudio: EstudioCreate,
    _: dict = Depends(requerir_roles("Administrador", "Recepcionista")),
):
    if not await db.pacientes.find_one({"ci": estudio.paciente_ci}, {"_id": 0}):
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    muestra = await db.muestras.find_one({"id": estudio.muestra_id}, {"_id": 0})
    if not muestra:
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    tarifa = await db.tarifas.find_one({"id": estudio.tarifa_id}, {"_id": 0})
    if not tarifa or tarifa.get("muestra_id") != estudio.muestra_id:
        raise HTTPException(
            status_code=400, detail="La tarifa no corresponde a la muestra."
        )
    if not await db.centros_salud.find_one(
        {"id": estudio.centro_salud_id}, {"_id": 0}
    ):
        raise HTTPException(status_code=404, detail="Centro de salud no encontrado.")
    if muestra.get("tipo_estudio") != estudio.tipo_estudio:
        raise HTTPException(
            status_code=400, detail="El tipo de estudio no corresponde a la muestra."
        )
    if estudio.cantidad < 1:
        raise HTTPException(
            status_code=422, detail="cantidad debe ser mayor que cero."
        )

    ahora = datetime.now(timezone.utc)
    doc = {
        **estudio.model_dump(),
        "codigo": await generar_codigo_estudio(estudio.tipo_estudio),
        "fecha_recepcion": ahora.strftime("%Y-%m-%d"),
        "hora_recepcion": ahora.strftime("%H:%M:%S"),
    }
    await db.estudios.insert_one(doc)
    return Estudio(**doc)


# ----------------------------- RESULTADOS BIOPSIA -----------------------------
@api.post("/resultados/biopsia", response_model=ResultadoBiopsia)
async def crear_resultado_biopsia(
    resultado: ResultadoBiopsiaCreate,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    estudio = await db.estudios.find_one(
        {"codigo": resultado.estudio_codigo}, {"_id": 0}
    )
    if not estudio:
        raise HTTPException(status_code=404, detail="Estudio no encontrado.")
    if estudio.get("tipo_estudio") != "Biopsia":
        raise HTTPException(status_code=400, detail="El estudio no es una biopsia.")
    if await db.resultados_biopsia.find_one(
        {"estudio_codigo": resultado.estudio_codigo}, {"_id": 0}
    ):
        raise HTTPException(status_code=400, detail="Resultado ya existe.")

    ahora = datetime.now(timezone.utc)
    doc = {
        **resultado.model_dump(),
        "fecha_llenado": ahora.strftime("%Y-%m-%d"),
        "hora_llenado": ahora.strftime("%H:%M:%S"),
        "usuario_id": actual["id"],
        "finalizado": False,
    }
    await db.resultados_biopsia.insert_one(doc)
    return ResultadoBiopsia(**doc)


@api.put("/resultados/biopsia/{estudio_codigo}", response_model=ResultadoBiopsia)
async def actualizar_resultado_biopsia(
    estudio_codigo: str,
    resultado: ResultadoBiopsiaCreate,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    existente = await db.resultados_biopsia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    if existente and existente.get("finalizado"):
        raise HTTPException(
            status_code=400,
            detail="El resultado ya fue finalizado y no puede ser editado.",
        )

    ahora = datetime.now(timezone.utc)
    cambios = {
        **resultado.model_dump(),
        "estudio_codigo": estudio_codigo,
        "fecha_llenado": ahora.strftime("%Y-%m-%d"),
        "hora_llenado": ahora.strftime("%H:%M:%S"),
        "usuario_id": actual["id"],
    }
    res = await db.resultados_biopsia.update_one(
        {"estudio_codigo": estudio_codigo}, {"$set": cambios}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
    actualizado = await db.resultados_biopsia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    return ResultadoBiopsia(**actualizado)


@api.put("/resultados/biopsia/{estudio_codigo}/finalizar")
async def finalizar_resultado_biopsia(
    estudio_codigo: str,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    ahora = datetime.now(timezone.utc)
    res = await db.resultados_biopsia.update_one(
        {"estudio_codigo": estudio_codigo, "finalizado": {"$ne": True}},
        {
            "$set": {
                "finalizado": True,
                "finalizado_por_nombre": actual["nombre"],
                "finalizado_por_cargo": actual.get("cargo") or "",
                "fecha_finalizacion": ahora.strftime("%Y-%m-%d"),
            }
        },
    )
    if res.matched_count == 0:
        actualizado = await db.resultados_biopsia.find_one(
            {"estudio_codigo": estudio_codigo}, {"_id": 0}
        )
        if not actualizado:
            raise HTTPException(status_code=404, detail="Resultado no encontrado.")
        return ResultadoBiopsia(**actualizado)
    actualizado = await db.resultados_biopsia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    return ResultadoBiopsia(**actualizado)


# ----------------------------- RESULTADOS CITOLOGÍA -----------------------------
@api.post("/resultados/citologia", response_model=ResultadoCitologia)
async def crear_resultado_citologia(
    resultado: ResultadoCitologiaCreate,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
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
    if await db.resultados_citologia.find_one(
        {"estudio_codigo": resultado.estudio_codigo}, {"_id": 0}
    ):
        raise HTTPException(status_code=400, detail="Resultado ya existe.")

    ahora = datetime.now(timezone.utc)
    doc = {
        **resultado.model_dump(),
        "fecha_llenado": ahora.strftime("%Y-%m-%d"),
        "hora_llenado": ahora.strftime("%H:%M:%S"),
        "usuario_id": actual["id"],
        "finalizado": False,
    }
    await db.resultados_citologia.insert_one(doc)
    return ResultadoCitologia(**doc)


@api.put("/resultados/citologia/{estudio_codigo}", response_model=ResultadoCitologia)
async def actualizar_resultado_citologia(
    estudio_codigo: str,
    resultado: ResultadoCitologiaCreate,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    existente = await db.resultados_citologia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    if existente and existente.get("finalizado"):
        raise HTTPException(
            status_code=400,
            detail="El resultado ya fue finalizado y no puede ser editado.",
        )

    ahora = datetime.now(timezone.utc)
    cambios = {
        **resultado.model_dump(),
        "estudio_codigo": estudio_codigo,
        "fecha_llenado": ahora.strftime("%Y-%m-%d"),
        "hora_llenado": ahora.strftime("%H:%M:%S"),
        "usuario_id": actual["id"],
    }
    res = await db.resultados_citologia.update_one(
        {"estudio_codigo": estudio_codigo}, {"$set": cambios}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
    actualizado = await db.resultados_citologia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    return ResultadoCitologia(**actualizado)


@api.put("/resultados/citologia/{estudio_codigo}/finalizar")
async def finalizar_resultado_citologia(
    estudio_codigo: str,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    ahora = datetime.now(timezone.utc)
    res = await db.resultados_citologia.update_one(
        {"estudio_codigo": estudio_codigo, "finalizado": {"$ne": True}},
        {
            "$set": {
                "finalizado": True,
                "finalizado_por_nombre": actual["nombre"],
                "finalizado_por_cargo": actual.get("cargo") or "",
                "fecha_finalizacion": ahora.strftime("%Y-%m-%d"),
            }
        },
    )
    if res.matched_count == 0:
        actualizado = await db.resultados_citologia.find_one(
            {"estudio_codigo": estudio_codigo}, {"_id": 0}
        )
        if not actualizado:
            raise HTTPException(status_code=404, detail="Resultado no encontrado.")
        return ResultadoCitologia(**actualizado)
    actualizado = await db.resultados_citologia.find_one(
        {"estudio_codigo": estudio_codigo}, {"_id": 0}
    )
    return ResultadoCitologia(**actualizado)


# ----------------------------- REPORTES -----------------------------
def obtener_rango_reporte(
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
        siguiente = (
            date(inicio.year + 1, 1, 1)
            if inicio.month == 12
            else date(inicio.year, inicio.month + 1, 1)
        )
        return inicio, siguiente - timedelta(days=1)
    if periodo == "rango":
        raise HTTPException(
            status_code=400,
            detail="Para el período rango se requieren desde y hasta.",
        )
    raise HTTPException(status_code=400, detail="Período inválido.")


def calcular_totales_reporte(registros: list[dict]) -> dict:
    citologias = [r for r in registros if r["tipo_estudio"] == "Citologia"]
    biopsias = [r for r in registros if r["tipo_estudio"] == "Biopsia"]
    return {
        "estudios": len(registros),
        "citologias": len(citologias),
        "biopsias": len(biopsias),
        "cantidad": sum(r["cantidad"] for r in registros),
        "monto": round(sum(r["total"] for r in registros), 2),
        "monto_citologias": round(sum(r["total"] for r in citologias), 2),
        "monto_biopsias": round(sum(r["total"] for r in biopsias), 2),
    }


@api.get("/reportes/registradores")
async def listar_registradores_reporte(
    _: dict = Depends(requerir_roles("Estadistica", "Administrador")),
):
    usuarios_biopsia = await db.resultados_biopsia.distinct("usuario_id")
    usuarios_citologia = await db.resultados_citologia.distinct("usuario_id")
    ids = list({str(u) for u in usuarios_biopsia + usuarios_citologia if u})
    if not ids:
        return []
    cursor = db.usuarios.find(
        {"id": {"$in": ids}}, {"_id": 0, "id": 1, "nombre": 1, "rol": 1}
    ).sort("nombre", 1)
    return [u async for u in cursor]


@api.get("/reportes")
async def generar_reporte(
    periodo: Literal["diario", "semanal", "mensual", "rango"] = "diario",
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    centro_salud_id: Optional[str] = None,
    tipo_estudio: Optional[Literal["Biopsia", "Citologia"]] = None,
    registrador_id: Optional[str] = None,
    _: dict = Depends(requerir_roles("Estadistica", "Administrador")),
):
    inicio, fin = obtener_rango_reporte(periodo, desde, hasta)
    centro_doc = (
        await db.centros_salud.find_one(
            {"id": centro_salud_id}, {"_id": 0, "nombre": 1}
        )
        if centro_salud_id
        else None
    )
    nombre_centro = (
        centro_doc.get("nombre")
        if centro_doc
        else ("Todos los centros de salud" if not centro_salud_id else centro_salud_id)
    )

    filtro: dict = {
        "fecha_recepcion": {"$gte": inicio.isoformat(), "$lte": fin.isoformat()}
    }
    if centro_salud_id:
        filtro["centro_salud_id"] = centro_salud_id
    if tipo_estudio:
        filtro["tipo_estudio"] = tipo_estudio
    if registrador_id:
        cods_b, cods_c = await asyncio.gather(
            db.resultados_biopsia.distinct(
                "estudio_codigo", {"usuario_id": registrador_id}
            ),
            db.resultados_citologia.distinct(
                "estudio_codigo", {"usuario_id": registrador_id}
            ),
        )
        codigos = cods_b + cods_c
        if not codigos:
            return {
                "desde": inicio.isoformat(),
                "hasta": fin.isoformat(),
                "centro_salud_id": centro_salud_id,
                "centro_salud_nombre": nombre_centro,
                "tipo_estudio": tipo_estudio,
                "registrador_id": registrador_id,
                "estudios": [],
                "citologias": [],
                "biopsias": [],
                "totales": calcular_totales_reporte([]),
            }
        filtro["codigo"] = {"$in": codigos}

    estudios = (
        await db.estudios.find(filtro, {"_id": 0})
        .sort([("fecha_recepcion", 1), ("codigo", 1)])
        .to_list(None)
    )
    codigos_estudios = [e["codigo"] for e in estudios]
    if not codigos_estudios:
        return {
            "desde": inicio.isoformat(),
            "hasta": fin.isoformat(),
            "centro_salud_id": centro_salud_id,
            "centro_salud_nombre": nombre_centro,
            "tipo_estudio": tipo_estudio,
            "registrador_id": registrador_id,
            "estudios": [],
            "citologias": [],
            "biopsias": [],
            "totales": calcular_totales_reporte([]),
        }

    res_b, res_c = await asyncio.gather(
        db.resultados_biopsia.find(
            {"estudio_codigo": {"$in": codigos_estudios}},
            {"_id": 0, "estudio_codigo": 1, "usuario_id": 1, "finalizado": 1},
        ).to_list(None),
        db.resultados_citologia.find(
            {"estudio_codigo": {"$in": codigos_estudios}},
            {"_id": 0, "estudio_codigo": 1, "usuario_id": 1, "finalizado": 1},
        ).to_list(None),
    )
    resultados_mapa = {str(r["estudio_codigo"]): r for r in res_b + res_c}

    cis = list({str(e["paciente_ci"]) for e in estudios if e.get("paciente_ci")})
    muestra_ids = list({str(e["muestra_id"]) for e in estudios if e.get("muestra_id")})
    tarifa_ids = list({str(e["tarifa_id"]) for e in estudios if e.get("tarifa_id")})
    centro_ids = list(
        {str(e["centro_salud_id"]) for e in estudios if e.get("centro_salud_id")}
    )
    usuario_ids = list(
        {str(r["usuario_id"]) for r in resultados_mapa.values() if r.get("usuario_id")}
    )

    pac_l, mue_l, tar_l, cen_l, usu_l = await asyncio.gather(
        db.pacientes.find(
            {"ci": {"$in": cis}},
            {
                "_id": 0,
                "ci": 1,
                "apellido_paterno": 1,
                "apellido_materno": 1,
                "nombres": 1,
            },
        ).to_list(None),
        db.muestras.find(
            {"id": {"$in": muestra_ids}}, {"_id": 0, "id": 1, "nombre": 1}
        ).to_list(None),
        db.tarifas.find(
            {"id": {"$in": tarifa_ids}}, {"_id": 0, "id": 1, "precio": 1}
        ).to_list(None),
        db.centros_salud.find(
            {"id": {"$in": centro_ids}}, {"_id": 0, "id": 1, "nombre": 1}
        ).to_list(None),
        db.usuarios.find(
            {"id": {"$in": usuario_ids}}, {"_id": 0, "id": 1, "nombre": 1}
        ).to_list(None),
    )
    pacientes = {str(p["ci"]): p for p in pac_l}
    muestras = {str(m["id"]): m for m in mue_l}
    tarifas = {str(t["id"]): t for t in tar_l}
    centros = {str(c["id"]): c for c in cen_l}
    usuarios = {str(u["id"]): u for u in usu_l}

    registros = []
    for e in estudios:
        p = pacientes.get(str(e.get("paciente_ci")), {})
        m = muestras.get(str(e.get("muestra_id")), {})
        t = tarifas.get(str(e.get("tarifa_id")), {})
        c = centros.get(str(e.get("centro_salud_id")), {})
        r = resultados_mapa.get(str(e["codigo"]), {})
        u = usuarios.get(str(r.get("usuario_id")), {})
        cantidad = int(e.get("cantidad", 1) or 1)
        precio = float(t.get("precio", 0) or 0)
        nombre_paciente = " ".join(
            parte
            for parte in (
                p.get("apellido_paterno"),
                p.get("apellido_materno"),
                p.get("nombres"),
            )
            if parte
        )
        registros.append(
            {
                "codigo": e["codigo"],
                "tipo_estudio": e["tipo_estudio"],
                "fecha_recepcion": e.get("fecha_recepcion"),
                "paciente": nombre_paciente or "N/A",
                "muestra": m.get("nombre") or "N/A",
                "centro_salud": c.get("nombre") or "N/A",
                "cod_factura_centro": e.get("cod_factura_centro", ""),
                "cantidad": cantidad,
                "precio_unitario": precio,
                "total": cantidad * precio,
                "registrador_id": (
                    str(r["usuario_id"]) if r.get("usuario_id") is not None else None
                ),
                "registrador_nombre": u.get("nombre"),
                "resultado_finalizado": bool(r.get("finalizado", False)),
            }
        )

    return {
        "desde": inicio.isoformat(),
        "hasta": fin.isoformat(),
        "centro_salud_id": centro_salud_id,
        "centro_salud_nombre": nombre_centro,
        "tipo_estudio": tipo_estudio,
        "registrador_id": registrador_id,
        "estudios": registros,
        "citologias": [r for r in registros if r["tipo_estudio"] == "Citologia"],
        "biopsias": [r for r in registros if r["tipo_estudio"] == "Biopsia"],
        "totales": calcular_totales_reporte(registros),
    }


@api.get("/reportes/estadistica")
async def reporte_estadistica(
    filtro: str,
    centro_salud_codigo: str,
    fecha: Optional[str] = None,
    mes: Optional[int] = None,
    anio: Optional[int] = None,
    fecha_inicio: Optional[str] = None,
    fecha_fin: Optional[str] = None,
    _: dict = Depends(requerir_roles("Estadistica", "Administrador")),
):
    query: dict = {"centro_salud_id": centro_salud_codigo}
    if filtro == "hoy":
        query["fecha_recepcion"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    elif filtro == "dia" and fecha:
        query["fecha_recepcion"] = fecha
    elif filtro == "mes" and mes and anio:
        query["fecha_recepcion"] = {"$regex": f"^{anio}-{str(mes).zfill(2)}"}
    elif filtro == "rango" and fecha_inicio and fecha_fin:
        query["fecha_recepcion"] = {"$gte": fecha_inicio, "$lte": fecha_fin}
    else:
        raise HTTPException(status_code=400, detail="Filtro inválido.")

    estudios = await db.estudios.find(query, {"_id": 0}).to_list(1000)
    citologias = []
    biopsias = []
    for est in estudios:
        paciente = await db.pacientes.find_one({"ci": est["paciente_ci"]}, {"_id": 0})
        muestra = await db.muestras.find_one({"id": est["muestra_id"]}, {"_id": 0})
        tarifa = await db.tarifas.find_one({"id": est["tarifa_id"]}, {"_id": 0})
        cantidad = int(est.get("cantidad", 1) or 1)
        precio = float(tarifa["precio"]) if tarifa else 0.0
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
            "cantidad": cantidad,
            "precio": precio,
            "total": cantidad * precio,
        }
        (citologias if est["tipo_estudio"] == "Citologia" else biopsias).append(item)

    centro = await db.centros_salud.find_one({"id": centro_salud_codigo}, {"_id": 0})
    return {
        "centro_salud": centro["nombre"] if centro else centro_salud_codigo,
        "citologias": citologias,
        "biopsias": biopsias,
        "total_citologias": sum(c["total"] for c in citologias),
        "total_biopsias": sum(b["total"] for b in biopsias),
    }


# ----------------------------- INICIO Y CIERRE -----------------------------
@app.on_event("startup")
async def inicializar_administrador():
    await db.usuarios.create_index([("email", 1)], name="ix_usuarios_email")
    await db.usuarios.create_index([("cu", 1)], name="ix_usuarios_cu")
    await db.tipos_muestras.create_index([("nombre", 1)], name="ix_tipos_muestras_nombre")
    await db.muestras.create_index(
        [("tipo_muestra_id", 1), ("nombre", 1)], name="ix_muestras_tipo_nombre"
    )
    await db.tarifas.create_index(
        [("muestra_id", 1), ("vigente", 1)], name="ix_tarifas_muestra_vigente"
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
        [("diagnostico", 1), ("vigente", 1)], name="ix_diagnosticos_vigente"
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

    admin = await db.usuarios.find_one({"email": ADMIN_EMAIL})
    if admin is None:
        await db.usuarios.insert_one(
            {
                "id": str(uuid.uuid4()),
                "email": ADMIN_EMAIL,
                "nombre": ADMIN_NAME,
                "rol": "Administrador",
                "password_hash": hash_password(ADMIN_PASSWORD),
                "created_at": iso(datetime.now(timezone.utc)),
                "cu": None,
            }
        )
        logger.info("Se creó el usuario administrador inicial.")
    elif not verificar_password(ADMIN_PASSWORD, admin["password_hash"]):
        await db.usuarios.update_one(
            {"email": ADMIN_EMAIL},
            {"$set": {"password_hash": hash_password(ADMIN_PASSWORD)}},
        )
        logger.info("Se sincronizó la clave del administrador con ADMIN_PASSWORD.")


app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def manejar_error_interno(request: Request, siguiente):
    try:
        return await siguiente(request)
    except Exception as error:
        logger.exception("Error interno en la solicitud.")
        origen = request.headers.get("origin", "*")
        return JSONResponse(
            status_code=500,
            content={"detail": f"Error interno en el servidor: {str(error)}"},
            headers={
                "Access-Control-Allow-Origin": origen,
                "Access-Control-Allow-Credentials": "true",
            },
        )


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)


@app.on_event("shutdown")
async def cerrar_cliente_db():
    client.close()
