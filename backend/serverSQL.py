"""Backend autónomo de Patología para SQL Server 2025 y ODBC Driver 18."""

import asyncio
import json
import logging
import os
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from ipaddress import ip_address, ip_network
from pathlib import Path
from typing import Any, List, Literal, Optional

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
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR.parent / ".env")
load_dotenv(ROOT_DIR / ".env")

# ----------------------------- CONFIG -----------------------------
JWT_SECRET_KEY = os.environ["JWT_SECRET"]
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRES_MIN = 60 * 8
ADMIN_EMAIL = os.environ["ADMIN_EMAIL"].lower().strip()
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
ADMIN_NAME = os.environ["ADMIN_NAME"]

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


# ----------------------------- DB SQL SERVER 2025 -----------------------------
COLUMNAS_ID = {
    "id",
    "tipo_muestra_id",
    "muestra_id",
    "tarifa_id",
    "centro_salud_id",
    "usuario_id",
    "flora_microbiana_id",
}


def _cadena_conexion() -> str:
    personalizada = os.getenv("SQLSERVER_CONNECTION_STRING", "").strip()
    if personalizada:
        return personalizada
    controlador = os.getenv("SQLSERVER_DRIVER", "ODBC Driver 18 for SQL Server")
    servidor = os.getenv("SQLSERVER_HOST", "localhost")
    base = os.getenv("SQLSERVER_DATABASE", "PatologiaDB")
    confiar_certificado = os.getenv("SQLSERVER_TRUST_SERVER_CERTIFICATE", "yes")
    autenticacion_integrada = os.getenv("SQLSERVER_TRUSTED_AUTH", "").lower() in {
        "1",
        "true",
        "yes",
        "si",
    }

    def entre_llaves(valor: str) -> str:
        texto = str(valor)
        if texto.startswith("{") and texto.endswith("}"):
            texto = texto[1:-1].replace("}}", "}")
        return "{" + texto.replace("}", "}}") + "}"

    partes = [
        f"DRIVER={entre_llaves(controlador)}",
        f"SERVER={entre_llaves(servidor)}",
        f"DATABASE={entre_llaves(base)}",
        "Encrypt=yes",
        f"TrustServerCertificate={confiar_certificado}",
    ]
    if autenticacion_integrada:
        partes.append("Trusted_Connection=yes")
    else:
        usuario = os.getenv("SQLSERVER_USER", "")
        contrasena = os.getenv("SQLSERVER_PASSWORD", "")
        if not usuario or not contrasena:
            raise RuntimeError(
                "Configure SQLSERVER_CONNECTION_STRING o SQLSERVER_USER y "
                "SQLSERVER_PASSWORD para conectar con SQL Server."
            )
        partes.extend((f"UID={entre_llaves(usuario)}", f"PWD={entre_llaves(contrasena)}"))
    return ";".join(partes)


def _conectar():
    try:
        import pyodbc
    except ImportError as error:
        raise RuntimeError(
            "Falta pyodbc. Instale backend/requirements-sql.txt en su computadora."
        ) from error
    return pyodbc.connect(_cadena_conexion(), timeout=10, autocommit=False)


def _limpiar_fila(fila: dict[str, Any]) -> dict[str, Any]:
    limpia: dict[str, Any] = {}
    for clave, valor in fila.items():
        if isinstance(valor, (datetime, date, time)):
            valor = valor.isoformat()
        elif isinstance(valor, Decimal):
            valor = float(valor)
        elif clave in COLUMNAS_ID and valor is not None:
            valor = str(valor)
        limpia[clave] = valor
    if isinstance(limpia.get("bethesda"), str):
        try:
            limpia["bethesda"] = json.loads(limpia["bethesda"])
        except json.JSONDecodeError:
            limpia["bethesda"] = []
    return limpia


async def sql(
    consulta: str,
    parametros: tuple[Any, ...] = (),
    *,
    uno: bool = False,
    escribir: bool = False,
) -> Any:
    def _ejecutar():
        conexion = _conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(consulta, parametros)
            if uno:
                fila = cursor.fetchone()
                resultado = (
                    _limpiar_fila(
                        dict(zip((c[0] for c in cursor.description or []), fila))
                    )
                    if fila is not None
                    else None
                )
                if escribir:
                    conexion.commit()
                return resultado
            if escribir:
                conexion.commit()
                return cursor.rowcount
            columnas = [c[0] for c in cursor.description or []]
            return [_limpiar_fila(dict(zip(columnas, f))) for f in cursor.fetchall()]
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    return await asyncio.to_thread(_ejecutar)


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

    usuario = await sql(
        "SELECT id,email,nombre,cargo,rol,password_hash,created_at,cu "
        "FROM dbo.usuarios WHERE id=?",
        (usuario_id,),
        uno=True,
    )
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
    usuario = await sql(
        "SELECT id,email,nombre,cargo,rol,password_hash,created_at,cu "
        "FROM dbo.usuarios WHERE email=?",
        (email,),
        uno=True,
    )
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
    usuario = await sql(
        "SELECT id,email,nombre,cargo,rol,created_at,cu FROM dbo.usuarios WHERE cu=?",
        (cu,),
        uno=True,
    )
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
    conteo = await sql("SELECT COUNT_BIG(*) AS total FROM dbo.usuarios", uno=True)
    filas = await sql(
        "SELECT id,email,nombre,cargo,rol,created_at,cu FROM dbo.usuarios "
        "ORDER BY created_at DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        ((pag - 1) * tam, tam),
    )
    return paginar([usuario_publico(u) for u in filas], int(conteo["total"]), pag, tam)


@api.get("/usuarios/list")
async def listar_usuarios_minimo(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    conteo = await sql("SELECT COUNT_BIG(*) AS total FROM dbo.usuarios", uno=True)
    filas = await sql(
        "SELECT id,nombre,rol FROM dbo.usuarios "
        "ORDER BY nombre ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        ((pag - 1) * tam, tam),
    )
    return paginar(filas, int(conteo["total"]), pag, tam)


@api.post("/usuarios", response_model=UserPublic, status_code=201)
async def crear_usuario(
    usuario: UserCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    email = usuario.email.lower().strip()
    cu = usuario.cu.strip() if usuario.cu else None
    if await sql("SELECT id FROM dbo.usuarios WHERE email=?", (email,), uno=True):
        raise HTTPException(status_code=400, detail="El email ya está registrado.")
    if cu and await sql("SELECT id FROM dbo.usuarios WHERE cu=?", (cu,), uno=True):
        raise HTTPException(status_code=400, detail="El C.U. ya está registrado.")

    creado = await sql(
        "INSERT INTO dbo.usuarios(email,nombre,cargo,rol,password_hash,cu) "
        "OUTPUT INSERTED.id,INSERTED.email,INSERTED.nombre,INSERTED.cargo,"
        "INSERTED.rol,INSERTED.created_at,INSERTED.cu VALUES(?,?,?,?,?,?)",
        (
            email,
            usuario.nombre,
            usuario.cargo.strip(),
            usuario.rol,
            hash_password(usuario.password),
            cu,
        ),
        uno=True,
        escribir=True,
    )
    return usuario_publico(creado)


@api.put("/usuarios/{user_id}", response_model=UserPublic)
async def actualizar_usuario(
    user_id: str,
    usuario: UserUpdate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    campos: list[str] = []
    valores: list[Any] = []
    if usuario.email is not None:
        email = usuario.email.lower().strip()
        existente = await sql(
            "SELECT id FROM dbo.usuarios WHERE email=? AND id<>?",
            (email, user_id),
            uno=True,
        )
        if existente:
            raise HTTPException(status_code=400, detail="El email ya está registrado.")
        campos.append("email=?")
        valores.append(email)
    if usuario.nombre is not None:
        campos.append("nombre=?")
        valores.append(usuario.nombre)
    if usuario.cargo is not None:
        campos.append("cargo=?")
        valores.append(usuario.cargo.strip())
    if usuario.rol is not None:
        campos.append("rol=?")
        valores.append(usuario.rol)
    if usuario.cu is not None:
        cu = usuario.cu.strip() or None
        if cu and await sql(
            "SELECT id FROM dbo.usuarios WHERE cu=? AND id<>?",
            (cu, user_id),
            uno=True,
        ):
            raise HTTPException(status_code=400, detail="El C.U. ya está registrado.")
        campos.append("cu=?")
        valores.append(cu)
    if usuario.password:
        campos.append("password_hash=?")
        valores.append(hash_password(usuario.password))
    if not campos:
        raise HTTPException(status_code=400, detail="Sin cambios.")

    afectadas = await sql(
        f"UPDATE dbo.usuarios SET {','.join(campos)} WHERE id=?",
        (*valores, user_id),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    actualizado = await sql(
        "SELECT id,email,nombre,cargo,rol,created_at,cu FROM dbo.usuarios WHERE id=?",
        (user_id,),
        uno=True,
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
    objetivo = await sql(
        "SELECT id,email FROM dbo.usuarios WHERE id=?", (user_id,), uno=True
    )
    if not objetivo:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    if objetivo["email"] == ADMIN_EMAIL:
        raise HTTPException(
            status_code=400, detail="No puedes eliminar el admin principal."
        )
    tiene_biopsia = await sql(
        "SELECT TOP 1 estudio_codigo FROM dbo.resultados_biopsia WHERE usuario_id=?",
        (user_id,),
        uno=True,
    )
    tiene_citologia = await sql(
        "SELECT TOP 1 estudio_codigo FROM dbo.resultados_citologia WHERE usuario_id=?",
        (user_id,),
        uno=True,
    )
    if tiene_biopsia or tiene_citologia:
        raise HTTPException(
            status_code=400,
            detail="No se puede eliminar: el usuario registró resultados médicos.",
        )
    await sql("DELETE FROM dbo.usuarios WHERE id=?", (user_id,), escribir=True)
    return {"ok": True}


# ----------------------------- TIPOS DE MUESTRAS -----------------------------
@api.get("/tipos-muestras")
async def listar_tipos_muestras(
    q: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    where = " WHERE LOWER(nombre) LIKE LOWER(?)" if q else ""
    params: tuple[Any, ...] = (f"%{q}%",) if q else ()
    conteo = await sql(
        f"SELECT COUNT_BIG(*) AS total FROM dbo.tipos_muestras{where}",
        params,
        uno=True,
    )
    filas = await sql(
        f"SELECT id,numero,nombre FROM dbo.tipos_muestras{where} "
        "ORDER BY nombre ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        (*params, (pag - 1) * tam, tam),
    )
    return paginar(filas, int(conteo["total"]), pag, tam)


@api.post("/tipos-muestras", response_model=TipoMuestra)
async def crear_tipo_muestra(
    tipo: TipoMuestraCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    if await sql(
        "SELECT id FROM dbo.tipos_muestras WHERE nombre=?", (tipo.nombre,), uno=True
    ):
        raise HTTPException(status_code=400, detail="Tipo de muestra ya existe.")
    creado = await sql(
        "INSERT INTO dbo.tipos_muestras(numero,nombre) "
        "OUTPUT INSERTED.id,INSERTED.numero,INSERTED.nombre VALUES(?,?)",
        (tipo.numero, tipo.nombre),
        uno=True,
        escribir=True,
    )
    return TipoMuestra(**creado)


@api.put("/tipos-muestras/{tipo_id}", response_model=TipoMuestra)
async def actualizar_tipo_muestra(
    tipo_id: str,
    tipo: TipoMuestraCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    if await sql(
        "SELECT id FROM dbo.tipos_muestras WHERE nombre=? AND id<>?",
        (tipo.nombre, tipo_id),
        uno=True,
    ):
        raise HTTPException(status_code=400, detail="Tipo de muestra ya existe.")
    afectadas = await sql(
        "UPDATE dbo.tipos_muestras SET numero=?,nombre=? WHERE id=?",
        (tipo.numero, tipo.nombre, tipo_id),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Tipo de muestra no encontrado.")
    actualizado = await sql(
        "SELECT id,numero,nombre FROM dbo.tipos_muestras WHERE id=?",
        (tipo_id,),
        uno=True,
    )
    return TipoMuestra(**actualizado)


@api.delete("/tipos-muestras/{tipo_id}")
async def eliminar_tipo_muestra(
    tipo_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await sql(
        "SELECT id FROM dbo.tipos_muestras WHERE id=?", (tipo_id,), uno=True
    ):
        raise HTTPException(status_code=404, detail="Tipo de muestra no encontrado.")
    if await sql(
        "SELECT TOP 1 id FROM dbo.muestras WHERE tipo_muestra_id=?",
        (tipo_id,),
        uno=True,
    ):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene muestras registradas."
        )
    await sql("DELETE FROM dbo.tipos_muestras WHERE id=?", (tipo_id,), escribir=True)
    return {"ok": True}


# ----------------------------- MUESTRAS -----------------------------
@api.get("/muestras")
async def listar_muestras(
    tipo_muestra_id: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    where = " WHERE tipo_muestra_id=?" if tipo_muestra_id else ""
    params: tuple[Any, ...] = (tipo_muestra_id,) if tipo_muestra_id else ()
    conteo = await sql(
        f"SELECT COUNT_BIG(*) AS total FROM dbo.muestras{where}", params, uno=True
    )
    filas = await sql(
        f"SELECT id,numero,nombre,tipo_estudio,tipo_muestra_id FROM dbo.muestras{where} "
        "ORDER BY nombre ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        (*params, (pag - 1) * tam, tam),
    )
    return paginar(filas, int(conteo["total"]), pag, tam)


@api.post("/muestras", response_model=Muestra)
async def crear_muestra(
    muestra: MuestraCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await sql(
        "SELECT id FROM dbo.tipos_muestras WHERE id=?",
        (muestra.tipo_muestra_id,),
        uno=True,
    ):
        raise HTTPException(status_code=404, detail="Tipo de muestra no encontrado.")
    if await sql(
        "SELECT id FROM dbo.muestras WHERE nombre=?", (muestra.nombre,), uno=True
    ):
        raise HTTPException(status_code=400, detail="Muestra ya existe.")
    creado = await sql(
        "INSERT INTO dbo.muestras(numero,nombre,tipo_estudio,tipo_muestra_id) "
        "OUTPUT INSERTED.id,INSERTED.numero,INSERTED.nombre,INSERTED.tipo_estudio,"
        "INSERTED.tipo_muestra_id VALUES(?,?,?,?)",
        (muestra.numero, muestra.nombre, muestra.tipo_estudio, muestra.tipo_muestra_id),
        uno=True,
        escribir=True,
    )
    return Muestra(**creado)


@api.put("/muestras/{muestra_id}", response_model=Muestra)
async def actualizar_muestra(
    muestra_id: str,
    muestra: MuestraCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    if await sql(
        "SELECT id FROM dbo.muestras WHERE nombre=? AND id<>?",
        (muestra.nombre, muestra_id),
        uno=True,
    ):
        raise HTTPException(status_code=400, detail="Muestra ya existe.")
    afectadas = await sql(
        "UPDATE dbo.muestras SET numero=?,nombre=? WHERE id=?",
        (muestra.numero, muestra.nombre, muestra_id),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    actualizado = await sql(
        "SELECT id,numero,nombre,tipo_estudio,tipo_muestra_id "
        "FROM dbo.muestras WHERE id=?",
        (muestra_id,),
        uno=True,
    )
    return Muestra(**actualizado)


@api.delete("/muestras/{muestra_id}")
async def eliminar_muestra(
    muestra_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await sql("SELECT id FROM dbo.muestras WHERE id=?", (muestra_id,), uno=True):
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    if await sql(
        "SELECT TOP 1 id FROM dbo.tarifas WHERE muestra_id=?", (muestra_id,), uno=True
    ):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene tarifas registradas."
        )
    await sql("DELETE FROM dbo.muestras WHERE id=?", (muestra_id,), escribir=True)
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
    condiciones: list[str] = []
    params: list[Any] = []
    if muestra_id:
        condiciones.append("muestra_id=?")
        params.append(muestra_id)
    if vigente is not None:
        condiciones.append("vigente=?")
        params.append(vigente)
    where = f" WHERE {' AND '.join(condiciones)}" if condiciones else ""
    conteo = await sql(
        f"SELECT COUNT_BIG(*) AS total FROM dbo.tarifas{where}",
        tuple(params),
        uno=True,
    )
    filas = await sql(
        "SELECT id,nombre,precio,nombre_descuento,monto_descuento,muestra_id,vigente "
        f"FROM dbo.tarifas{where} ORDER BY nombre ASC "
        "OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        (*params, (pag - 1) * tam, tam),
    )
    return paginar(filas, int(conteo["total"]), pag, tam)


@api.post("/tarifas", response_model=Tarifa)
async def crear_tarifa(
    tarifa: TarifaCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await sql(
        "SELECT id FROM dbo.muestras WHERE id=?", (tarifa.muestra_id,), uno=True
    ):
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    if await sql(
        "SELECT id FROM dbo.tarifas WHERE nombre=? AND precio=?",
        (tarifa.nombre, tarifa.precio),
        uno=True,
    ):
        raise HTTPException(
            status_code=400, detail="Tarifa con el mismo precio ya existe."
        )
    creado = await sql(
        "INSERT INTO dbo.tarifas(nombre,precio,nombre_descuento,monto_descuento,"
        "muestra_id,vigente) OUTPUT INSERTED.id,INSERTED.nombre,INSERTED.precio,"
        "INSERTED.nombre_descuento,INSERTED.monto_descuento,INSERTED.muestra_id,"
        "INSERTED.vigente VALUES(?,?,?,?,?,?)",
        (
            tarifa.nombre,
            tarifa.precio,
            tarifa.nombre_descuento,
            tarifa.monto_descuento,
            tarifa.muestra_id,
            tarifa.vigente,
        ),
        uno=True,
        escribir=True,
    )
    return Tarifa(**creado)


@api.put("/tarifas/{tarifa_id}", response_model=Tarifa)
async def actualizar_tarifa(
    tarifa_id: str,
    tarifa: TarifaCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    if await sql(
        "SELECT id FROM dbo.tarifas WHERE nombre=? AND precio=? AND id<>?",
        (tarifa.nombre, tarifa.precio, tarifa_id),
        uno=True,
    ):
        raise HTTPException(
            status_code=400, detail="Tarifa con el mismo precio ya existe."
        )
    afectadas = await sql(
        "UPDATE dbo.tarifas SET nombre=?,precio=?,nombre_descuento=?,"
        "monto_descuento=?,vigente=? WHERE id=?",
        (
            tarifa.nombre,
            tarifa.precio,
            tarifa.nombre_descuento,
            tarifa.monto_descuento,
            tarifa.vigente,
            tarifa_id,
        ),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Tarifa no encontrada.")
    actualizado = await sql(
        "SELECT id,nombre,precio,nombre_descuento,monto_descuento,muestra_id,vigente "
        "FROM dbo.tarifas WHERE id=?",
        (tarifa_id,),
        uno=True,
    )
    return Tarifa(**actualizado)


@api.delete("/tarifas/{tarifa_id}")
async def eliminar_tarifa(
    tarifa_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await sql("SELECT id FROM dbo.tarifas WHERE id=?", (tarifa_id,), uno=True):
        raise HTTPException(status_code=404, detail="Tarifa no encontrada.")
    if await sql(
        "SELECT TOP 1 codigo FROM dbo.estudios WHERE tarifa_id=?",
        (tarifa_id,),
        uno=True,
    ):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene estudios registrados."
        )
    await sql("DELETE FROM dbo.tarifas WHERE id=?", (tarifa_id,), escribir=True)
    return {"ok": True}


# ----------------------------- CENTROS DE SALUD -----------------------------
@api.get("/centros-salud")
async def listar_centros_salud(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    conteo = await sql("SELECT COUNT_BIG(*) AS total FROM dbo.centros_salud", uno=True)
    filas = await sql(
        "SELECT id,nombre,direccion,telefono,email FROM dbo.centros_salud "
        "ORDER BY nombre ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        ((pag - 1) * tam, tam),
    )
    return paginar(filas, int(conteo["total"]), pag, tam)


@api.post("/centros-salud", response_model=CentroSalud)
async def crear_centro_salud(
    centro: CentroSaludCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    if await sql(
        "SELECT id FROM dbo.centros_salud WHERE nombre=?", (centro.nombre,), uno=True
    ):
        raise HTTPException(status_code=400, detail="Centro de salud ya existe.")
    creado = await sql(
        "INSERT INTO dbo.centros_salud(nombre,direccion,telefono,email) "
        "OUTPUT INSERTED.id,INSERTED.nombre,INSERTED.direccion,INSERTED.telefono,"
        "INSERTED.email VALUES(?,?,?,?)",
        (centro.nombre, centro.direccion, centro.telefono, centro.email),
        uno=True,
        escribir=True,
    )
    return CentroSalud(**creado)


@api.put("/centros-salud/{centro_id}", response_model=CentroSalud)
async def actualizar_centro_salud(
    centro_id: str,
    centro: CentroSaludCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    if await sql(
        "SELECT id FROM dbo.centros_salud WHERE nombre=? AND id<>?",
        (centro.nombre, centro_id),
        uno=True,
    ):
        raise HTTPException(status_code=400, detail="Centro de salud ya existe.")
    afectadas = await sql(
        "UPDATE dbo.centros_salud SET nombre=?,direccion=?,telefono=?,email=? WHERE id=?",
        (centro.nombre, centro.direccion, centro.telefono, centro.email, centro_id),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Centro de salud no encontrado.")
    actualizado = await sql(
        "SELECT id,nombre,direccion,telefono,email FROM dbo.centros_salud WHERE id=?",
        (centro_id,),
        uno=True,
    )
    return CentroSalud(**actualizado)


@api.delete("/centros-salud/{centro_id}")
async def eliminar_centro_salud(
    centro_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await sql(
        "SELECT id FROM dbo.centros_salud WHERE id=?", (centro_id,), uno=True
    ):
        raise HTTPException(status_code=404, detail="Centro de salud no encontrado.")
    if await sql(
        "SELECT TOP 1 codigo FROM dbo.estudios WHERE centro_salud_id=?",
        (centro_id,),
        uno=True,
    ):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: tiene estudios registrados."
        )
    await sql("DELETE FROM dbo.centros_salud WHERE id=?", (centro_id,), escribir=True)
    return {"ok": True}


# ----------------------------- PACIENTES -----------------------------
@api.get("/pacientes")
async def listar_pacientes(
    search: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    where = ""
    params: tuple[Any, ...] = ()
    if search:
        where = (
            " WHERE LOWER(ci) LIKE LOWER(?) OR LOWER(apellido_paterno) LIKE LOWER(?) "
            "OR LOWER(apellido_materno) LIKE LOWER(?) OR LOWER(nombres) LIKE LOWER(?)"
        )
        patron = f"%{search}%"
        params = (patron, patron, patron, patron)
    conteo = await sql(
        f"SELECT COUNT_BIG(*) AS total FROM dbo.pacientes{where}", params, uno=True
    )
    filas = await sql(
        "SELECT ci,apellido_paterno,apellido_materno,nombres,sexo,fecha_nacimiento,"
        f"direccion,telefono FROM dbo.pacientes{where} "
        "ORDER BY apellido_paterno,apellido_materno,nombres "
        "OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        (*params, (pag - 1) * tam, tam),
    )
    return paginar(filas, int(conteo["total"]), pag, tam)


@api.post("/pacientes", response_model=Paciente)
async def crear_paciente(
    paciente: PacienteCreate,
    _: dict = Depends(requerir_roles("Administrador", "Recepcionista")),
):
    if await sql("SELECT ci FROM dbo.pacientes WHERE ci=?", (paciente.ci,), uno=True):
        raise HTTPException(status_code=400, detail="Paciente ya existe.")
    await sql(
        "INSERT INTO dbo.pacientes(ci,apellido_paterno,apellido_materno,nombres,"
        "sexo,fecha_nacimiento,direccion,telefono) VALUES(?,?,?,?,?,?,?,?)",
        (
            paciente.ci,
            paciente.apellido_paterno,
            paciente.apellido_materno,
            paciente.nombres,
            paciente.sexo,
            paciente.fecha_nacimiento,
            paciente.direccion,
            paciente.telefono,
        ),
        escribir=True,
    )
    return Paciente(**paciente.model_dump())


@api.put("/pacientes/{ci}", response_model=Paciente)
async def actualizar_paciente(
    ci: str,
    paciente: PacienteCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    afectadas = await sql(
        "UPDATE dbo.pacientes SET apellido_paterno=?,apellido_materno=?,nombres=?,"
        "sexo=?,fecha_nacimiento=?,direccion=?,telefono=? WHERE ci=?",
        (
            paciente.apellido_paterno,
            paciente.apellido_materno,
            paciente.nombres,
            paciente.sexo,
            paciente.fecha_nacimiento,
            paciente.direccion,
            paciente.telefono,
            ci,
        ),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    actualizado = await sql(
        "SELECT ci,apellido_paterno,apellido_materno,nombres,sexo,fecha_nacimiento,"
        "direccion,telefono FROM dbo.pacientes WHERE ci=?",
        (ci,),
        uno=True,
    )
    return Paciente(**actualizado)


@api.patch("/pacientes/{ci}/telefono", response_model=Paciente)
async def actualizar_telefono_paciente(
    ci: str,
    datos: PacienteUpdate,
    _: dict = Depends(obtener_usuario_actual),
):
    afectadas = await sql(
        "UPDATE dbo.pacientes SET telefono=? WHERE ci=?",
        (datos.telefono, ci),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    actualizado = await sql(
        "SELECT ci,apellido_paterno,apellido_materno,nombres,sexo,fecha_nacimiento,"
        "direccion,telefono FROM dbo.pacientes WHERE ci=?",
        (ci,),
        uno=True,
    )
    return Paciente(**actualizado)


@api.delete("/pacientes/{ci}")
async def eliminar_paciente(
    ci: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await sql("SELECT ci FROM dbo.pacientes WHERE ci=?", (ci,), uno=True):
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    if await sql(
        "SELECT TOP 1 codigo FROM dbo.estudios WHERE paciente_ci=?", (ci,), uno=True
    ):
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: el paciente tiene estudios."
        )
    await sql("DELETE FROM dbo.pacientes WHERE ci=?", (ci,), escribir=True)
    return {"ok": True}


# ----------------------------- TIPOS FLORA MICROBIANA -----------------------------
@api.get("/tipos-flora")
async def listar_tipos_flora(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    where = " WHERE vigente=?" if vigente is not None else ""
    params: tuple[Any, ...] = (vigente,) if vigente is not None else ()
    conteo = await sql(
        f"SELECT COUNT_BIG(*) AS total FROM dbo.tipos_flora{where}", params, uno=True
    )
    filas = await sql(
        f"SELECT id,tipo,vigente FROM dbo.tipos_flora{where} "
        "ORDER BY tipo ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        (*params, (pag - 1) * tam, tam),
    )
    return paginar(filas, int(conteo["total"]), pag, tam)


@api.post("/tipos-flora", response_model=TipoFloraMicrobiana)
async def crear_tipo_flora(
    tipo: TipoFloraMicrobianaCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    if await sql("SELECT id FROM dbo.tipos_flora WHERE tipo=?", (tipo.tipo,), uno=True):
        raise HTTPException(status_code=400, detail="Tipo de Flora ya existe.")
    creado = await sql(
        "INSERT INTO dbo.tipos_flora(tipo,vigente) "
        "OUTPUT INSERTED.id,INSERTED.tipo,INSERTED.vigente VALUES(?,?)",
        (tipo.tipo, tipo.vigente),
        uno=True,
        escribir=True,
    )
    return TipoFloraMicrobiana(**creado)


@api.put("/tipos-flora/{tipo_id}", response_model=TipoFloraMicrobiana)
async def actualizar_tipo_flora(
    tipo_id: str,
    tipo: TipoFloraMicrobianaCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    if await sql(
        "SELECT id FROM dbo.tipos_flora WHERE tipo=? AND id<>?",
        (tipo.tipo, tipo_id),
        uno=True,
    ):
        raise HTTPException(status_code=400, detail="Tipo de Flora ya existe.")
    afectadas = await sql(
        "UPDATE dbo.tipos_flora SET tipo=?,vigente=? WHERE id=?",
        (tipo.tipo, tipo.vigente, tipo_id),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Tipo de Flora no encontrada.")
    actualizado = await sql(
        "SELECT id,tipo,vigente FROM dbo.tipos_flora WHERE id=?", (tipo_id,), uno=True
    )
    return TipoFloraMicrobiana(**actualizado)


@api.delete("/tipos-flora/{tipo_id}")
async def eliminar_tipo_flora(
    tipo_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await sql("SELECT id FROM dbo.tipos_flora WHERE id=?", (tipo_id,), uno=True):
        raise HTTPException(status_code=404, detail="Tipo de Flora no encontrada.")
    if await sql(
        "SELECT TOP 1 estudio_codigo FROM dbo.resultados_citologia "
        "WHERE flora_microbiana_id=?",
        (tipo_id,),
        uno=True,
    ):
        raise HTTPException(
            status_code=400,
            detail="No se puede eliminar: está asignada a resultados de citología.",
        )
    await sql("DELETE FROM dbo.tipos_flora WHERE id=?", (tipo_id,), escribir=True)
    return {"ok": True}


# ----------------------------- DIAGNÓSTICOS -----------------------------
@api.get("/diagnosticos")
async def listar_diagnosticos(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    where = " WHERE vigente=?" if vigente is not None else ""
    params: tuple[Any, ...] = (vigente,) if vigente is not None else ()
    conteo = await sql(
        f"SELECT COUNT_BIG(*) AS total FROM dbo.diagnosticos{where}", params, uno=True
    )
    filas = await sql(
        f"SELECT id,diagnostico,vigente FROM dbo.diagnosticos{where} "
        "ORDER BY diagnostico ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        (*params, (pag - 1) * tam, tam),
    )
    return paginar(filas, int(conteo["total"]), pag, tam)


@api.post("/diagnosticos", response_model=Diagnostico)
async def crear_diagnostico(
    diagnostico: DiagnosticoCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    if await sql(
        "SELECT id FROM dbo.diagnosticos WHERE diagnostico=?",
        (diagnostico.diagnostico,),
        uno=True,
    ):
        raise HTTPException(status_code=400, detail="Diagnóstico ya existe.")
    creado = await sql(
        "INSERT INTO dbo.diagnosticos(diagnostico,vigente) "
        "OUTPUT INSERTED.id,INSERTED.diagnostico,INSERTED.vigente VALUES(?,?)",
        (diagnostico.diagnostico, diagnostico.vigente),
        uno=True,
        escribir=True,
    )
    return Diagnostico(**creado)


@api.put("/diagnosticos/{diag_id}", response_model=Diagnostico)
async def actualizar_diagnostico(
    diag_id: str,
    diagnostico: DiagnosticoCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    if await sql(
        "SELECT id FROM dbo.diagnosticos WHERE diagnostico=? AND id<>?",
        (diagnostico.diagnostico, diag_id),
        uno=True,
    ):
        raise HTTPException(status_code=400, detail="Diagnóstico ya existe.")
    afectadas = await sql(
        "UPDATE dbo.diagnosticos SET diagnostico=?,vigente=? WHERE id=?",
        (diagnostico.diagnostico, diagnostico.vigente, diag_id),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Diagnóstico no encontrado.")
    actualizado = await sql(
        "SELECT id,diagnostico,vigente FROM dbo.diagnosticos WHERE id=?",
        (diag_id,),
        uno=True,
    )
    return Diagnostico(**actualizado)


@api.delete("/diagnosticos/{diag_id}")
async def eliminar_diagnostico(
    diag_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await sql(
        "SELECT id FROM dbo.diagnosticos WHERE id=?", (diag_id,), uno=True
    ):
        raise HTTPException(status_code=404, detail="Diagnóstico no encontrado.")
    await sql("DELETE FROM dbo.diagnosticos WHERE id=?", (diag_id,), escribir=True)
    return {"ok": True}


# ----------------------------- BETHESDA -----------------------------
@api.get("/bethesda")
async def listar_bethesda(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    where = " WHERE vigente=?" if vigente is not None else ""
    params: tuple[Any, ...] = (vigente,) if vigente is not None else ()
    conteo = await sql(
        f"SELECT COUNT_BIG(*) AS total FROM dbo.bethesda{where}", params, uno=True
    )
    filas = await sql(
        f"SELECT id,tipo,vigente FROM dbo.bethesda{where} "
        "ORDER BY tipo ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        (*params, (pag - 1) * tam, tam),
    )
    return paginar(filas, int(conteo["total"]), pag, tam)


@api.post("/bethesda", response_model=Bethesda)
async def crear_bethesda(
    bethesda: BethesdaCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    if await sql(
        "SELECT id FROM dbo.bethesda WHERE tipo=?", (bethesda.tipo,), uno=True
    ):
        raise HTTPException(status_code=400, detail="Bethesda ya existe.")
    creado = await sql(
        "INSERT INTO dbo.bethesda(tipo,vigente) "
        "OUTPUT INSERTED.id,INSERTED.tipo,INSERTED.vigente VALUES(?,?)",
        (bethesda.tipo, bethesda.vigente),
        uno=True,
        escribir=True,
    )
    return Bethesda(**creado)


@api.put("/bethesda/{beth_id}", response_model=Bethesda)
async def actualizar_bethesda(
    beth_id: str,
    bethesda: BethesdaCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    if await sql(
        "SELECT id FROM dbo.bethesda WHERE tipo=? AND id<>?",
        (bethesda.tipo, beth_id),
        uno=True,
    ):
        raise HTTPException(status_code=400, detail="Bethesda ya existe.")
    afectadas = await sql(
        "UPDATE dbo.bethesda SET tipo=?,vigente=? WHERE id=?",
        (bethesda.tipo, bethesda.vigente, beth_id),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Bethesda no encontrado.")
    actualizado = await sql(
        "SELECT id,tipo,vigente FROM dbo.bethesda WHERE id=?", (beth_id,), uno=True
    )
    return Bethesda(**actualizado)


@api.delete("/bethesda/{beth_id}")
async def eliminar_bethesda(
    beth_id: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await sql("SELECT id FROM dbo.bethesda WHERE id=?", (beth_id,), uno=True):
        raise HTTPException(status_code=404, detail="Bethesda no encontrado.")
    await sql("DELETE FROM dbo.bethesda WHERE id=?", (beth_id,), escribir=True)
    return {"ok": True}


# ----------------------------- ESTUDIOS -----------------------------
def _reservar_codigo_estudio(tipo_estudio: str, ahora: datetime) -> str:
    prefijo = "B" if tipo_estudio == "Biopsia" else "C"
    anio = ahora.year
    conexion = _conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(
            "SELECT siguiente_numero FROM dbo.contadores_estudios "
            "WITH (UPDLOCK,HOLDLOCK) WHERE tipo_estudio=? AND anio=?",
            (tipo_estudio, anio),
        )
        fila = cursor.fetchone()
        if fila is None:
            numero = 1
            cursor.execute(
                "INSERT INTO dbo.contadores_estudios(tipo_estudio,anio,siguiente_numero) "
                "VALUES(?,?,?)",
                (tipo_estudio, anio, 2),
            )
        else:
            numero = int(fila[0])
            cursor.execute(
                "UPDATE dbo.contadores_estudios SET siguiente_numero=? "
                "WHERE tipo_estudio=? AND anio=?",
                (numero + 1, tipo_estudio, anio),
            )
        conexion.commit()
        return f"{prefijo}-{numero:04d}-{anio}"
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


@api.get("/estudios")
async def listar_estudios(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    conteo = await sql("SELECT COUNT_BIG(*) AS total FROM dbo.estudios", uno=True)
    filas = await sql(
        "SELECT codigo,tipo_estudio,paciente_ci,muestra_id,tarifa_id,cantidad,"
        "precio_final,medico_solicitante,centro_salud_id,cod_factura_centro,"
        "fecha_recepcion,hora_recepcion FROM dbo.estudios "
        "ORDER BY fecha_recepcion DESC,codigo DESC "
        "OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        ((pag - 1) * tam, tam),
    )
    return paginar(filas, int(conteo["total"]), pag, tam)


@api.get("/estudios/{codigo}")
async def obtener_estudio(
    codigo: str, _: dict = Depends(obtener_usuario_actual)
):
    estudio = await sql(
        "SELECT * FROM dbo.estudios WHERE codigo=?", (codigo,), uno=True
    )
    if not estudio:
        raise HTTPException(status_code=404, detail="Estudio no encontrado.")
    paciente = await sql(
        "SELECT * FROM dbo.pacientes WHERE ci=?", (estudio["paciente_ci"],), uno=True
    )
    if not paciente:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    muestra = await sql(
        "SELECT * FROM dbo.muestras WHERE id=?", (estudio["muestra_id"],), uno=True
    )
    centro = await sql(
        "SELECT * FROM dbo.centros_salud WHERE id=?",
        (estudio["centro_salud_id"],),
        uno=True,
    )
    tabla_resultado = (
        "dbo.resultados_biopsia"
        if estudio["tipo_estudio"] == "Biopsia"
        else "dbo.resultados_citologia"
    )
    resultado = await sql(
        f"SELECT * FROM {tabla_resultado} WHERE estudio_codigo=?",
        (codigo,),
        uno=True,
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
    if not await sql(
        "SELECT ci FROM dbo.pacientes WHERE ci=?", (estudio.paciente_ci,), uno=True
    ):
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    muestra = await sql(
        "SELECT id,tipo_estudio FROM dbo.muestras WHERE id=?",
        (estudio.muestra_id,),
        uno=True,
    )
    if not muestra:
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    tarifa = await sql(
        "SELECT id,muestra_id FROM dbo.tarifas WHERE id=?",
        (estudio.tarifa_id,),
        uno=True,
    )
    if not tarifa or tarifa["muestra_id"] != estudio.muestra_id:
        raise HTTPException(
            status_code=400, detail="La tarifa no corresponde a la muestra."
        )
    if not await sql(
        "SELECT id FROM dbo.centros_salud WHERE id=?",
        (estudio.centro_salud_id,),
        uno=True,
    ):
        raise HTTPException(status_code=404, detail="Centro de salud no encontrado.")
    if muestra["tipo_estudio"] != estudio.tipo_estudio:
        raise HTTPException(
            status_code=400, detail="El tipo de estudio no corresponde a la muestra."
        )
    if estudio.cantidad < 1:
        raise HTTPException(
            status_code=422, detail="cantidad debe ser mayor que cero."
        )

    ahora = datetime.now(timezone.utc)
    codigo = await asyncio.to_thread(
        _reservar_codigo_estudio, estudio.tipo_estudio, ahora
    )
    fecha_recepcion = ahora.strftime("%Y-%m-%d")
    hora_recepcion = ahora.strftime("%H:%M:%S")
    await sql(
        "INSERT INTO dbo.estudios(codigo,tipo_estudio,paciente_ci,muestra_id,"
        "tarifa_id,cantidad,precio_final,medico_solicitante,centro_salud_id,"
        "cod_factura_centro,fecha_recepcion,hora_recepcion) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            codigo,
            estudio.tipo_estudio,
            estudio.paciente_ci,
            estudio.muestra_id,
            estudio.tarifa_id,
            estudio.cantidad,
            estudio.precio_final,
            estudio.medico_solicitante,
            estudio.centro_salud_id,
            estudio.cod_factura_centro,
            fecha_recepcion,
            hora_recepcion,
        ),
        escribir=True,
    )
    return Estudio(
        **estudio.model_dump(),
        codigo=codigo,
        fecha_recepcion=fecha_recepcion,
        hora_recepcion=hora_recepcion,
    )


# ----------------------------- RESULTADOS BIOPSIA -----------------------------
@api.post("/resultados/biopsia", response_model=ResultadoBiopsia)
async def crear_resultado_biopsia(
    resultado: ResultadoBiopsiaCreate,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    estudio = await sql(
        "SELECT tipo_estudio FROM dbo.estudios WHERE codigo=?",
        (resultado.estudio_codigo,),
        uno=True,
    )
    if not estudio:
        raise HTTPException(status_code=404, detail="Estudio no encontrado.")
    if estudio["tipo_estudio"] != "Biopsia":
        raise HTTPException(status_code=400, detail="El estudio no es una biopsia.")
    if await sql(
        "SELECT estudio_codigo FROM dbo.resultados_biopsia WHERE estudio_codigo=?",
        (resultado.estudio_codigo,),
        uno=True,
    ):
        raise HTTPException(status_code=400, detail="Resultado ya existe.")

    ahora = datetime.now(timezone.utc)
    fecha_llenado = ahora.strftime("%Y-%m-%d")
    hora_llenado = ahora.strftime("%H:%M:%S")
    await sql(
        "INSERT INTO dbo.resultados_biopsia(estudio_codigo,material,"
        "diagnostico_clinico,examen_macroscopico,examen_microscopico,"
        "diagnostico,sugerencias,fecha_llenado,hora_llenado,usuario_id,finalizado) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,0)",
        (
            resultado.estudio_codigo,
            resultado.material,
            resultado.diagnostico_clinico,
            resultado.examen_macroscopico,
            resultado.examen_microscopico,
            resultado.diagnostico,
            resultado.sugerencias,
            fecha_llenado,
            hora_llenado,
            actual["id"],
        ),
        escribir=True,
    )
    return ResultadoBiopsia(
        **resultado.model_dump(),
        fecha_llenado=fecha_llenado,
        hora_llenado=hora_llenado,
        usuario_id=actual["id"],
        finalizado=False,
    )


@api.put("/resultados/biopsia/{estudio_codigo}", response_model=ResultadoBiopsia)
async def actualizar_resultado_biopsia(
    estudio_codigo: str,
    resultado: ResultadoBiopsiaCreate,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    existente = await sql(
        "SELECT finalizado FROM dbo.resultados_biopsia WHERE estudio_codigo=?",
        (estudio_codigo,),
        uno=True,
    )
    if existente and existente["finalizado"]:
        raise HTTPException(
            status_code=400,
            detail="El resultado ya fue finalizado y no puede ser editado.",
        )

    ahora = datetime.now(timezone.utc)
    afectadas = await sql(
        "UPDATE dbo.resultados_biopsia SET material=?,diagnostico_clinico=?,"
        "examen_macroscopico=?,examen_microscopico=?,diagnostico=?,sugerencias=?,"
        "fecha_llenado=?,hora_llenado=?,usuario_id=? WHERE estudio_codigo=?",
        (
            resultado.material,
            resultado.diagnostico_clinico,
            resultado.examen_macroscopico,
            resultado.examen_microscopico,
            resultado.diagnostico,
            resultado.sugerencias,
            ahora.strftime("%Y-%m-%d"),
            ahora.strftime("%H:%M:%S"),
            actual["id"],
            estudio_codigo,
        ),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
    actualizado = await sql(
        "SELECT * FROM dbo.resultados_biopsia WHERE estudio_codigo=?",
        (estudio_codigo,),
        uno=True,
    )
    return ResultadoBiopsia(**actualizado)


@api.put("/resultados/biopsia/{estudio_codigo}/finalizar")
async def finalizar_resultado_biopsia(
    estudio_codigo: str,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    ahora = datetime.now(timezone.utc)
    await sql(
        "UPDATE dbo.resultados_biopsia SET finalizado=1,"
        "finalizado_por_nombre=?,finalizado_por_cargo=?,fecha_finalizacion=? "
        "WHERE estudio_codigo=? AND finalizado=0",
        (
            actual["nombre"],
            actual.get("cargo") or "",
            ahora.strftime("%Y-%m-%d"),
            estudio_codigo,
        ),
        escribir=True,
    )
    actualizado = await sql(
        "SELECT * FROM dbo.resultados_biopsia WHERE estudio_codigo=?",
        (estudio_codigo,),
        uno=True,
    )
    if not actualizado:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
    return ResultadoBiopsia(**actualizado)


# ----------------------------- RESULTADOS CITOLOGÍA -----------------------------
@api.post("/resultados/citologia", response_model=ResultadoCitologia)
async def crear_resultado_citologia(
    resultado: ResultadoCitologiaCreate,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    estudio = await sql(
        "SELECT tipo_estudio FROM dbo.estudios WHERE codigo=?",
        (resultado.estudio_codigo,),
        uno=True,
    )
    if not estudio:
        raise HTTPException(status_code=404, detail="Estudio no encontrado.")
    if estudio["tipo_estudio"] != "Citologia":
        raise HTTPException(status_code=400, detail="El estudio no es una citología.")
    if not await sql(
        "SELECT id FROM dbo.tipos_flora WHERE id=?",
        (resultado.flora_microbiana_id,),
        uno=True,
    ):
        raise HTTPException(status_code=404, detail="Tipo de flora no encontrado.")
    if await sql(
        "SELECT estudio_codigo FROM dbo.resultados_citologia WHERE estudio_codigo=?",
        (resultado.estudio_codigo,),
        uno=True,
    ):
        raise HTTPException(status_code=400, detail="Resultado ya existe.")

    ahora = datetime.now(timezone.utc)
    fecha_llenado = ahora.strftime("%Y-%m-%d")
    hora_llenado = ahora.strftime("%H:%M:%S")
    await sql(
        "INSERT INTO dbo.resultados_citologia(estudio_codigo,resultado_muestra,"
        "causa_insatisfactorio,diagnostico_clinico,bethesda,flora_microbiana_id,"
        "diagnostico,sugerencias,fecha_llenado,hora_llenado,usuario_id,finalizado) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,0)",
        (
            resultado.estudio_codigo,
            resultado.resultado_muestra,
            resultado.causa_insatisfactorio,
            resultado.diagnostico_clinico,
            json.dumps(resultado.bethesda, ensure_ascii=False),
            resultado.flora_microbiana_id,
            resultado.diagnostico,
            resultado.sugerencias,
            fecha_llenado,
            hora_llenado,
            actual["id"],
        ),
        escribir=True,
    )
    return ResultadoCitologia(
        **resultado.model_dump(),
        fecha_llenado=fecha_llenado,
        hora_llenado=hora_llenado,
        usuario_id=actual["id"],
        finalizado=False,
    )


@api.put("/resultados/citologia/{estudio_codigo}", response_model=ResultadoCitologia)
async def actualizar_resultado_citologia(
    estudio_codigo: str,
    resultado: ResultadoCitologiaCreate,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    existente = await sql(
        "SELECT finalizado FROM dbo.resultados_citologia WHERE estudio_codigo=?",
        (estudio_codigo,),
        uno=True,
    )
    if existente and existente["finalizado"]:
        raise HTTPException(
            status_code=400,
            detail="El resultado ya fue finalizado y no puede ser editado.",
        )

    ahora = datetime.now(timezone.utc)
    afectadas = await sql(
        "UPDATE dbo.resultados_citologia SET resultado_muestra=?,"
        "causa_insatisfactorio=?,diagnostico_clinico=?,bethesda=?,"
        "flora_microbiana_id=?,diagnostico=?,sugerencias=?,fecha_llenado=?,"
        "hora_llenado=?,usuario_id=? WHERE estudio_codigo=?",
        (
            resultado.resultado_muestra,
            resultado.causa_insatisfactorio,
            resultado.diagnostico_clinico,
            json.dumps(resultado.bethesda, ensure_ascii=False),
            resultado.flora_microbiana_id,
            resultado.diagnostico,
            resultado.sugerencias,
            ahora.strftime("%Y-%m-%d"),
            ahora.strftime("%H:%M:%S"),
            actual["id"],
            estudio_codigo,
        ),
        escribir=True,
    )
    if afectadas == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
    actualizado = await sql(
        "SELECT * FROM dbo.resultados_citologia WHERE estudio_codigo=?",
        (estudio_codigo,),
        uno=True,
    )
    return ResultadoCitologia(**actualizado)


@api.put("/resultados/citologia/{estudio_codigo}/finalizar")
async def finalizar_resultado_citologia(
    estudio_codigo: str,
    actual: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    ahora = datetime.now(timezone.utc)
    await sql(
        "UPDATE dbo.resultados_citologia SET finalizado=1,"
        "finalizado_por_nombre=?,finalizado_por_cargo=?,fecha_finalizacion=? "
        "WHERE estudio_codigo=? AND finalizado=0",
        (
            actual["nombre"],
            actual.get("cargo") or "",
            ahora.strftime("%Y-%m-%d"),
            estudio_codigo,
        ),
        escribir=True,
    )
    actualizado = await sql(
        "SELECT * FROM dbo.resultados_citologia WHERE estudio_codigo=?",
        (estudio_codigo,),
        uno=True,
    )
    if not actualizado:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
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
    return await sql(
        "SELECT DISTINCT u.id,u.nombre,u.rol FROM dbo.usuarios u "
        "INNER JOIN ("
        "SELECT usuario_id FROM dbo.resultados_biopsia "
        "UNION SELECT usuario_id FROM dbo.resultados_citologia"
        ") r ON r.usuario_id=u.id ORDER BY u.nombre"
    )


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
    condiciones = ["e.fecha_recepcion BETWEEN ? AND ?"]
    params: list[Any] = [inicio.isoformat(), fin.isoformat()]
    if centro_salud_id:
        try:
            centro_id_sql = int(centro_salud_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Centro de salud inválido.")
        condiciones.append("e.centro_salud_id=?")
        params.append(centro_id_sql)
    if tipo_estudio:
        condiciones.append("e.tipo_estudio=?")
        params.append(tipo_estudio)
    if registrador_id:
        try:
            registrador_id_sql = int(registrador_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Registrador inválido.")
        condiciones.append("u.id=?")
        params.append(registrador_id_sql)

    filas = await sql(
        "SELECT e.codigo,e.tipo_estudio,e.fecha_recepcion,e.cod_factura_centro,"
        "e.cantidad,COALESCE(t.precio,0) AS precio_unitario,"
        "p.apellido_paterno,p.apellido_materno,p.nombres,"
        "m.nombre AS nombre_muestra,c.nombre AS centro_salud,"
        "u.id AS registrador_id,u.nombre AS registrador_nombre,"
        "CASE WHEN rb.estudio_codigo IS NULL AND rc.estudio_codigo IS NULL "
        "THEN 0 ELSE COALESCE(rb.finalizado,rc.finalizado,0) END "
        "AS resultado_finalizado "
        "FROM dbo.estudios e "
        "LEFT JOIN dbo.pacientes p ON p.ci=e.paciente_ci "
        "LEFT JOIN dbo.muestras m ON m.id=e.muestra_id "
        "LEFT JOIN dbo.tarifas t ON t.id=e.tarifa_id "
        "LEFT JOIN dbo.centros_salud c ON c.id=e.centro_salud_id "
        "LEFT JOIN dbo.resultados_biopsia rb "
        "ON rb.estudio_codigo=e.codigo AND e.tipo_estudio=N'Biopsia' "
        "LEFT JOIN dbo.resultados_citologia rc "
        "ON rc.estudio_codigo=e.codigo AND e.tipo_estudio=N'Citologia' "
        "LEFT JOIN dbo.usuarios u ON u.id=COALESCE(rb.usuario_id,rc.usuario_id) "
        f"WHERE {' AND '.join(condiciones)} ORDER BY e.fecha_recepcion,e.codigo",
        tuple(params),
    )
    centro = (
        await sql(
            "SELECT nombre FROM dbo.centros_salud WHERE id=?",
            (int(centro_salud_id),),
            uno=True,
        )
        if centro_salud_id
        else None
    )
    registros = []
    for fila in filas:
        cantidad = int(fila.get("cantidad") or 1)
        precio = float(fila.get("precio_unitario") or 0)
        nombre_paciente = " ".join(
            parte
            for parte in (
                fila.get("apellido_paterno"),
                fila.get("apellido_materno"),
                fila.get("nombres"),
            )
            if parte
        )
        reg_id = fila.get("registrador_id")
        registros.append(
            {
                "codigo": fila["codigo"],
                "tipo_estudio": fila["tipo_estudio"],
                "fecha_recepcion": fila["fecha_recepcion"],
                "paciente": nombre_paciente or "N/A",
                "muestra": fila.get("nombre_muestra") or "N/A",
                "centro_salud": fila.get("centro_salud") or "N/A",
                "cod_factura_centro": fila.get("cod_factura_centro") or "",
                "cantidad": cantidad,
                "precio_unitario": precio,
                "total": cantidad * precio,
                "registrador_id": str(reg_id) if reg_id is not None else None,
                "registrador_nombre": fila.get("registrador_nombre"),
                "resultado_finalizado": bool(fila.get("resultado_finalizado")),
            }
        )
    return {
        "desde": inicio.isoformat(),
        "hasta": fin.isoformat(),
        "centro_salud_id": centro_salud_id,
        "centro_salud_nombre": (
            centro["nombre"]
            if centro
            else ("Todos los centros de salud" if not centro_salud_id else centro_salud_id)
        ),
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
    condiciones = ["e.centro_salud_id=?"]
    params: list[Any] = [centro_salud_codigo]
    if filtro == "hoy":
        condiciones.append("e.fecha_recepcion=?")
        params.append(datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    elif filtro == "dia" and fecha:
        condiciones.append("e.fecha_recepcion=?")
        params.append(fecha)
    elif filtro == "mes" and mes and anio:
        condiciones.append("YEAR(e.fecha_recepcion)=? AND MONTH(e.fecha_recepcion)=?")
        params.extend((anio, mes))
    elif filtro == "rango" and fecha_inicio and fecha_fin:
        condiciones.append("e.fecha_recepcion BETWEEN ? AND ?")
        params.extend((fecha_inicio, fecha_fin))
    else:
        raise HTTPException(status_code=400, detail="Filtro inválido.")

    filas = await sql(
        "SELECT e.codigo,e.fecha_recepcion,e.tipo_estudio,e.cod_factura_centro,"
        "e.cantidad,COALESCE(t.precio,0) AS precio,p.apellido_paterno,"
        "p.apellido_materno,p.nombres,m.nombre AS nombre_muestra "
        "FROM dbo.estudios e "
        "LEFT JOIN dbo.pacientes p ON p.ci=e.paciente_ci "
        "LEFT JOIN dbo.muestras m ON m.id=e.muestra_id "
        "LEFT JOIN dbo.tarifas t ON t.id=e.tarifa_id "
        f"WHERE {' AND '.join(condiciones)} ORDER BY e.fecha_recepcion,e.codigo",
        tuple(params),
    )
    centro = await sql(
        "SELECT nombre FROM dbo.centros_salud WHERE id=?",
        (centro_salud_codigo,),
        uno=True,
    )
    citologias = []
    biopsias = []
    for fila in filas:
        item = {
            "codigo": fila["codigo"],
            "fecha": fila["fecha_recepcion"],
            "paciente": " ".join(
                parte
                for parte in (
                    fila.get("apellido_paterno"),
                    fila.get("apellido_materno"),
                    fila.get("nombres"),
                )
                if parte
            )
            or "N/A",
            "muestra": fila.get("nombre_muestra") or "N/A",
            "cod_centro_salud": fila.get("cod_factura_centro") or "",
            "cantidad": fila["cantidad"],
            "precio": float(fila["precio"]),
            "total": float(fila["cantidad"] * fila["precio"]),
        }
        (citologias if fila["tipo_estudio"] == "Citologia" else biopsias).append(item)

    return {
        "centro_salud": centro["nombre"] if centro else centro_salud_codigo,
        "citologias": citologias,
        "biopsias": biopsias,
        "total_citologias": sum(c["total"] for c in citologias),
        "total_biopsias": sum(b["total"] for b in biopsias),
    }


# ----------------------------- INICIO -----------------------------
@app.on_event("startup")
async def inicializar_administrador():
    admin = await sql(
        "SELECT id,password_hash FROM dbo.usuarios WHERE email=?",
        (ADMIN_EMAIL,),
        uno=True,
    )
    if admin is None:
        await sql(
            "INSERT INTO dbo.usuarios(email,nombre,rol,password_hash) VALUES(?,?,?,?)",
            (ADMIN_EMAIL, ADMIN_NAME, "Administrador", hash_password(ADMIN_PASSWORD)),
            escribir=True,
        )
        logger.info("Se creó el usuario administrador inicial.")
    elif not verificar_password(ADMIN_PASSWORD, admin["password_hash"]):
        await sql(
            "UPDATE dbo.usuarios SET password_hash=? WHERE id=?",
            (hash_password(ADMIN_PASSWORD), admin["id"]),
            escribir=True,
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
        logger.exception("Error interno en la solicitud SQL.")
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
