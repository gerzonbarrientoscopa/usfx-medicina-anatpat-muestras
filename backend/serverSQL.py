"""Backend autónomo de Patología para SQL Server 2025 y ODBC Driver 18."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from ipaddress import ip_address, ip_network
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any, Literal, Optional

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

RAIZ_BACKEND = Path(__file__).parent
load_dotenv(RAIZ_BACKEND.parent / ".env")
load_dotenv(RAIZ_BACKEND / ".env")

CLAVE_JWT = os.environ["JWT_SECRET"]
ALGORITMO_JWT = "HS256"
MINUTOS_TOKEN = 60 * 8
CORREO_ADMIN = os.environ["ADMIN_EMAIL"].lower().strip()
CLAVE_ADMIN = os.environ["ADMIN_PASSWORD"]
NOMBRE_ADMIN = os.environ["ADMIN_NAME"]
SEGURIDAD = HTTPBearer()
REGISTRO = logging.getLogger(__name__)

app = FastAPI()
api = APIRouter(prefix="/api")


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
    rol: Optional[Literal["Administrador", "Recepcionista", "Medico", "Estadistica"]] = None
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
    tipo_estudio: str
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
    tipo_estudio: str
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


class ResultadoCitologiaBase(BaseModel):
    estudio_codigo: str
    resultado_muestra: str
    causa_insatisfactorio: str
    diagnostico_clinico: str
    bethesda: list[str]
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


def _cadena_conexion() -> str:
    personalizada = os.getenv("SQLSERVER_CONNECTION_STRING", "").strip()
    if personalizada:
        return personalizada
    controlador = "ODBC Driver 18 for SQL Server"
    servidor = os.getenv("SQLSERVER_HOST", "localhost")
    base = os.getenv("SQLSERVER_DATABASE", "PatologiaDB")
    confiar_certificado = os.getenv("SQLSERVER_TRUST_SERVER_CERTIFICATE", "yes")
    autenticacion_integrada = os.getenv("SQLSERVER_TRUSTED_AUTH", "").lower() in {
        "1", "true", "yes", "si",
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


def _abrir_conexion():
    try:
        import pyodbc
    except ImportError as error:
        raise RuntimeError(
            "Falta pyodbc. Instale backend/requirements-sql.txt en su computadora."
        ) from error
    return pyodbc.connect(_cadena_conexion(), timeout=10)


def _formatear_valor(valor: Any) -> Any:
    if isinstance(valor, (datetime, date, time)):
        return valor.isoformat()
    return valor


COLUMNAS_ID_IDENTIDAD = {
    "id",
    "tipo_muestra_id",
    "muestra_id",
    "tarifa_id",
    "centro_salud_id",
    "usuario_id",
    "flora_microbiana_id",
}


def _normalizar_identificadores(registro: dict[str, Any]) -> dict[str, Any]:
    for columna in COLUMNAS_ID_IDENTIDAD:
        if registro.get(columna) is not None:
            registro[columna] = str(registro[columna])
    return registro


def _filas_a_diccionarios(cursor) -> list[dict[str, Any]]:
    columnas = [columna[0] for columna in cursor.description or []]
    salida = []
    for fila in cursor.fetchall():
        registro = _normalizar_identificadores(
            {
                nombre: _formatear_valor(valor)
                for nombre, valor in zip(columnas, fila)
            }
        )
        if isinstance(registro.get("bethesda"), str):
            try:
                registro["bethesda"] = json.loads(registro["bethesda"])
            except json.JSONDecodeError:
                registro["bethesda"] = []
        salida.append(registro)
    return salida


def _ejecutar_sql_sincrono(
    consulta: str,
    parametros: tuple[Any, ...] = (),
    modo: str = "todos",
) -> Any:
    conexion = _abrir_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute(consulta, parametros)
        if modo == "uno":
            fila = cursor.fetchone()
            if fila is None:
                return None
            nombres = [columna[0] for columna in cursor.description or []]
            registro = _normalizar_identificadores(
                {
                    nombre: _formatear_valor(valor)
                    for nombre, valor in zip(nombres, fila)
                }
            )
            if isinstance(registro.get("bethesda"), str):
                try:
                    registro["bethesda"] = json.loads(registro["bethesda"])
                except json.JSONDecodeError:
                    registro["bethesda"] = []
            conexion.commit()
            return registro
        if modo == "todos":
            return _filas_a_diccionarios(cursor)
        conexion.commit()
        return cursor.rowcount
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


async def consultar_sql(
    consulta: str, parametros: tuple[Any, ...] = (), modo: str = "todos"
) -> Any:
    return await asyncio.to_thread(
        _ejecutar_sql_sincrono, consulta, parametros, modo
    )


async def buscar_uno(consulta: str, parametros: tuple[Any, ...] = ()):
    return await consultar_sql(consulta, parametros, "uno")


async def buscar_todos(consulta: str, parametros: tuple[Any, ...] = ()):
    return await consultar_sql(consulta, parametros, "todos")


async def ejecutar_cambio(consulta: str, parametros: tuple[Any, ...] = ()) -> int:
    return await consultar_sql(consulta, parametros, "cambio")


def crear_respuesta_paginada(
    elementos: list[dict], total: int, pag: int, tam: int
) -> dict:
    return {
        "items": elementos,
        "total": total,
        "page": pag,
        "size": tam,
        "pages": max(1, (total + tam - 1) // tam),
    }


async def obtener_pagina_sql(
    tabla_y_filtros: str,
    parametros: tuple[Any, ...],
    orden: str,
    pag: int,
    tam: int,
    seleccion: str = "*",
) -> dict:
    conteo = await buscar_uno(
        f"SELECT COUNT_BIG(*) AS total FROM {tabla_y_filtros}", parametros
    )
    total = int(conteo["total"] if conteo else 0)
    elementos = await buscar_todos(
        f"SELECT {seleccion} FROM {tabla_y_filtros} ORDER BY {orden} "
        "OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        (*parametros, (pag - 1) * tam, tam),
    )
    return crear_respuesta_paginada(elementos, total, pag, tam)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_password(password: str, hash_guardado: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hash_guardado.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def crear_token(
    usuario_id: str,
    correo: str,
    rol: str,
    metodo_autenticacion: Optional[str] = None,
) -> str:
    carga = {
        "sub": usuario_id,
        "email": correo,
        "rol": rol,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=MINUTOS_TOKEN),
        "type": "access",
    }
    if metodo_autenticacion:
        carga["auth_method"] = metodo_autenticacion
    return jwt.encode(carga, CLAVE_JWT, algorithm=ALGORITMO_JWT)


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


async def obtener_usuario_actual(
    credenciales: HTTPAuthorizationCredentials = Depends(SEGURIDAD),
) -> dict:
    try:
        carga = jwt.decode(
            credenciales.credentials, CLAVE_JWT, algorithms=[ALGORITMO_JWT]
        )
        usuario_id = carga.get("sub")
        correo = carga.get("email")
        if not usuario_id:
            raise HTTPException(status_code=401, detail="Token inválido.")
    except InvalidTokenError as error:
        raise HTTPException(status_code=401, detail="Token inválido.") from error
    usuario = await buscar_uno(
        "SELECT id,email,nombre,rol,password_hash,created_at,cu "
        "FROM dbo.usuarios WHERE id=? AND email=?",
        (usuario_id, correo),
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


def _serializar_modelo(modelo: BaseModel) -> dict:
    datos = modelo.model_dump()
    if isinstance(datos.get("bethesda"), list):
        datos["bethesda"] = json.dumps(datos["bethesda"], ensure_ascii=False)
    return datos


def _parametro_entero(request: Request, nombre: str, predeterminado: int, minimo: int, maximo: int | None = None) -> int:
    try:
        valor = int(request.query_params.get(nombre, predeterminado))
    except (ValueError, TypeError) as error:
        raise HTTPException(status_code=422, detail=f"{nombre} debe ser un entero.") from error
    if valor < minimo or (maximo is not None and valor > maximo):
        raise HTTPException(status_code=422, detail=f"{nombre} está fuera del rango permitido.")
    return valor


def _crear_insert(
    tabla: str, datos: dict[str, Any], devolver_id: bool = False
) -> tuple[str, tuple[Any, ...]]:
    columnas = tuple(datos)
    consulta = (
        f"INSERT INTO dbo.{tabla} ({','.join(f'[{columna}]' for columna in columnas)}) "
        f"{'OUTPUT INSERTED.id ' if devolver_id else ''}"
        f"VALUES ({','.join('?' for _ in columnas)})"
    )
    return consulta, tuple(datos[columna] for columna in columnas)


def _crear_update(
    tabla: str, clave: str, valor_clave: Any, datos: dict[str, Any]
) -> tuple[str, tuple[Any, ...]]:
    columnas = tuple(datos)
    consulta = (
        f"UPDATE dbo.{tabla} SET "
        + ",".join(f"[{columna}]=?" for columna in columnas)
        + f" WHERE [{clave}]=?"
    )
    return consulta, (*tuple(datos[columna] for columna in columnas), valor_clave)


async def _existe(consulta: str, parametros: tuple[Any, ...] = ()) -> bool:
    return await buscar_uno(consulta, parametros) is not None


@api.post("/auth/login", response_model=LoginResponse)
async def iniciar_sesion(datos: LoginRequest, respuesta: Response):
    correo = datos.email.lower().strip()
    usuario = await buscar_uno(
        "SELECT id,email,nombre,rol,password_hash,created_at,cu "
        "FROM dbo.usuarios WHERE email=?",
        (correo,),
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
        max_age=MINUTOS_TOKEN * 60,
        path="/",
    )
    return {
        "token": token,
        "usuario": {
            "id": usuario["id"],
            "email": usuario["email"],
            "nombre": usuario["nombre"],
            "rol": usuario["rol"],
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
    usuario = await buscar_uno(
        "SELECT id,email,nombre,rol,created_at,cu FROM dbo.usuarios WHERE cu=?",
        (cu,),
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
        max_age=MINUTOS_TOKEN * 60,
        path="/",
    )
    return {"token": token, "usuario": UserPublic(**usuario)}


@api.post("/auth/logout")
async def cerrar_sesion(respuesta: Response):
    respuesta.delete_cookie("access_token", path="/")
    return {"ok": True}


@api.get("/auth/me", response_model=UserPublic)
async def obtener_perfil(usuario: dict = Depends(obtener_usuario_actual)):
    return UserPublic(**usuario)


@api.get("/usuarios")
async def listar_usuarios(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(requerir_roles("Administrador")),
):
    pagina = await obtener_pagina_sql(
        "dbo.usuarios",
        (),
        "created_at DESC",
        pag,
        tam,
        "id,email,nombre,rol,created_at,cu",
    )
    pagina["items"] = [UserPublic(**fila).model_dump() for fila in pagina["items"]]
    return pagina


@api.get("/usuarios/list")
async def listar_usuarios_minimo(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    total = await buscar_uno("SELECT COUNT_BIG(*) AS total FROM dbo.usuarios")
    filas = await buscar_todos(
        "SELECT id,nombre,rol FROM dbo.usuarios ORDER BY nombre "
        "OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        ((pag - 1) * tam, tam),
    )
    cantidad = int(total["total"] if total else 0)
    return {
        "items": filas,
        "total": cantidad,
        "page": pag,
        "size": tam,
        "pages": max(1, (cantidad + tam - 1) // tam),
    }


@api.post("/usuarios", response_model=UserPublic, status_code=201)
async def crear_usuario(
    usuario: UserCreate, _: dict = Depends(requerir_roles("Administrador"))
):
    correo = usuario.email.lower().strip()
    codigo_universitario = usuario.cu.strip() if usuario.cu else None
    if await _existe("SELECT id FROM dbo.usuarios WHERE email=?", (correo,)):
        raise HTTPException(status_code=400, detail="El email ya está registrado.")
    if codigo_universitario and await _existe(
        "SELECT id FROM dbo.usuarios WHERE cu=?", (codigo_universitario,)
    ):
        raise HTTPException(status_code=400, detail="El C.U. ya está registrado.")
    consulta, parametros = _crear_insert(
        "usuarios",
        {
            "email": correo,
            "nombre": usuario.nombre,
            "rol": usuario.rol,
            "password_hash": hash_password(usuario.password),
            "cu": codigo_universitario,
        },
        devolver_id=True,
    )
    insertado = await buscar_uno(consulta, parametros)
    identificador = insertado["id"]
    fila = await buscar_uno(
        "SELECT id,email,nombre,rol,created_at,cu FROM dbo.usuarios WHERE id=?",
        (identificador,),
    )
    return UserPublic(**fila)


@api.put("/usuarios/{user_id}", response_model=UserPublic)
async def actualizar_usuario(
    user_id: str,
    usuario: UserUpdate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    cambios = {}
    if usuario.nombre is not None:
        cambios["nombre"] = usuario.nombre
    if usuario.rol is not None:
        cambios["rol"] = usuario.rol
    if usuario.cu is not None:
        codigo = usuario.cu.strip() or None
        existente = (
            await buscar_uno(
                "SELECT id FROM dbo.usuarios WHERE cu=? AND id<>?",
                (codigo, user_id),
            )
            if codigo
            else None
        )
        if existente:
            raise HTTPException(status_code=400, detail="El C.U. ya está registrado.")
        cambios["cu"] = codigo
    if usuario.password:
        cambios["password_hash"] = hash_password(usuario.password)
    if not cambios:
        raise HTTPException(status_code=400, detail="Sin cambios.")
    consulta, parametros = _crear_update("usuarios", "id", user_id, cambios)
    if await ejecutar_cambio(consulta, parametros) == 0:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    actualizado = await buscar_uno(
        "SELECT id,email,nombre,rol,created_at,cu FROM dbo.usuarios WHERE id=?",
        (user_id,),
    )
    return UserPublic(**actualizado)


@api.delete("/usuarios/{user_id}")
async def eliminar_usuario(
    user_id: str, actual: dict = Depends(requerir_roles("Administrador"))
):
    if user_id == actual["id"]:
        raise HTTPException(
            status_code=400, detail="No puedes eliminar tu propio usuario."
        )
    objetivo = await buscar_uno(
        "SELECT id,email FROM dbo.usuarios WHERE id=?", (user_id,)
    )
    if not objetivo:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    if objetivo["email"].lower() == CORREO_ADMIN:
        raise HTTPException(
            status_code=400, detail="No puedes eliminar el admin principal."
        )
    if await _existe(
        "SELECT TOP 1 estudio_codigo FROM dbo.resultados_biopsia WHERE usuario_id=?",
        (user_id,),
    ) or await _existe(
        "SELECT TOP 1 estudio_codigo FROM dbo.resultados_citologia WHERE usuario_id=?",
        (user_id,),
    ):
        raise HTTPException(
            status_code=400,
            detail="No se puede eliminar: el usuario registró resultados médicos.",
        )
    await ejecutar_cambio("DELETE FROM dbo.usuarios WHERE id=?", (user_id,))
    return {"ok": True}


async def _listar_catalogo(
    tabla: str,
    orden: str,
    pag: int,
    tam: int,
    condiciones: tuple[str, ...] = (),
    parametros: tuple[Any, ...] = (),
) -> dict:
    consulta_desde = "dbo." + tabla
    if condiciones:
        consulta_desde += " WHERE " + " AND ".join(condiciones)
    return await obtener_pagina_sql(
        consulta_desde, parametros, orden, pag, tam
    )


@api.get("/tipos-muestras")
async def listar_tipos_muestras(
    q: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    condiciones = ("LOWER(nombre) LIKE LOWER(?)",) if q else ()
    parametros = (f"%{q}%",) if q else ()
    return await _listar_catalogo(
        "tipos_muestras", "nombre", pag, tam, condiciones, parametros
    )


@api.get("/muestras")
async def listar_muestras(
    tipo_muestra_id: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    condiciones = ("tipo_muestra_id=?",) if tipo_muestra_id else ()
    parametros = (tipo_muestra_id,) if tipo_muestra_id else ()
    return await _listar_catalogo(
        "muestras", "nombre", pag, tam, condiciones, parametros
    )


@api.get("/tarifas")
async def listar_tarifas(
    muestra_id: Optional[str] = None,
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    condiciones = []
    parametros = []
    if muestra_id:
        condiciones.append("muestra_id=?")
        parametros.append(muestra_id)
    if vigente is not None:
        condiciones.append("vigente=?")
        parametros.append(vigente)
    return await _listar_catalogo(
        "tarifas", "nombre", pag, tam, tuple(condiciones), tuple(parametros)
    )


@api.get("/centros-salud")
async def listar_centros_salud(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    return await _listar_catalogo("centros_salud", "nombre", pag, tam)


@api.get("/tipos-flora")
async def listar_tipos_flora(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    condiciones = ("vigente=?",) if vigente is not None else ()
    parametros = (vigente,) if vigente is not None else ()
    return await _listar_catalogo(
        "tipos_flora", "tipo", pag, tam, condiciones, parametros
    )


@api.get("/diagnosticos")
async def listar_diagnosticos(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    condiciones = ("vigente=?",) if vigente is not None else ()
    parametros = (vigente,) if vigente is not None else ()
    return await _listar_catalogo(
        "diagnosticos", "diagnostico", pag, tam, condiciones, parametros
    )


@api.get("/bethesda")
async def listar_bethesda(
    vigente: Optional[bool] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    condiciones = ("vigente=?",) if vigente is not None else ()
    parametros = (vigente,) if vigente is not None else ()
    return await _listar_catalogo(
        "bethesda", "tipo", pag, tam, condiciones, parametros
    )


def registrar_rutas_catalogo(
    *,
    tabla: str,
    ruta: str,
    nombre_parametro: str,
    modelo: type[BaseModel],
    modelo_respuesta: type[BaseModel],
    campos_creacion: tuple[str, ...],
    campos_actualizacion: tuple[str, ...],
    clave_unica: tuple[str, ...],
    mensaje_duplicado: str,
    mensaje_no_encontrado: str,
    consulta_relacion: str | None = None,
    mensaje_relacion: str | None = None,
    validar_relacion: tuple[str, str, str] | None = None,
) -> None:
    async def crear(
        entrada: BaseModel,
        _: dict = Depends(requerir_roles("Administrador")),
    ):
        datos = _serializar_modelo(entrada)
        for campo_fk, tabla_fk, columna_fk in ([validar_relacion] if validar_relacion else []):
            if not await _existe(
                f"SELECT TOP 1 [{columna_fk}] FROM dbo.{tabla_fk} WHERE [{columna_fk}]=?",
                (datos[campo_fk],),
            ):
                raise HTTPException(status_code=404, detail=mensaje_relacion)
        condiciones = " AND ".join(f"[{campo}]=?" for campo in clave_unica)
        valores = tuple(datos[campo] for campo in clave_unica)
        if await _existe(
            f"SELECT TOP 1 [{clave_unica[0]}] FROM dbo.{tabla} WHERE {condiciones}",
            valores,
        ):
            raise HTTPException(status_code=400, detail=mensaje_duplicado)
        columnas = {campo: datos[campo] for campo in campos_creacion}
        consulta, parametros = _crear_insert(tabla, columnas, devolver_id=True)
        insertado = await buscar_uno(consulta, parametros)
        datos["id"] = insertado["id"]
        return modelo_respuesta(**datos)

    async def actualizar(
        entrada: BaseModel,
        request: Request,
        _: dict = Depends(requerir_roles("Administrador")),
    ):
        identificador = request.path_params[nombre_parametro]
        origen = _serializar_modelo(entrada)
        cambios = {campo: origen[campo] for campo in campos_actualizacion}
        if not cambios:
            raise HTTPException(status_code=400, detail="Sin cambios.")
        for campo_fk, tabla_fk, columna_fk in ([validar_relacion] if validar_relacion else []):
            if campo_fk in cambios and not await _existe(
                f"SELECT TOP 1 [{columna_fk}] FROM dbo.{tabla_fk} WHERE [{columna_fk}]=?",
                (cambios[campo_fk],),
            ):
                raise HTTPException(status_code=404, detail=mensaje_relacion)
        if clave_unica:
            condiciones = " AND ".join(f"[{campo}]=?" for campo in clave_unica)
            valores = tuple(cambios[campo] for campo in clave_unica if campo in cambios)
            if len(valores) == len(clave_unica):
                existente = await buscar_uno(
                    f"SELECT TOP 1 [id] FROM dbo.{tabla} WHERE {condiciones} AND [id]<>?",
                    (*valores, identificador),
                )
                if existente:
                    raise HTTPException(status_code=400, detail=mensaje_duplicado)
        consulta, parametros = _crear_update(tabla, "id", identificador, cambios)
        if await ejecutar_cambio(consulta, parametros) == 0:
            raise HTTPException(status_code=404, detail=mensaje_no_encontrado)
        actualizado = await buscar_uno(
            f"SELECT * FROM dbo.{tabla} WHERE id=?", (identificador,)
        )
        return modelo_respuesta(**actualizado)

    async def eliminar(
        request: Request, _: dict = Depends(requerir_roles("Administrador"))
    ):
        identificador = request.path_params[nombre_parametro]
        actual = await buscar_uno(
            f"SELECT id FROM dbo.{tabla} WHERE id=?", (identificador,)
        )
        if not actual:
            raise HTTPException(status_code=404, detail=mensaje_no_encontrado)
        if consulta_relacion and await _existe(consulta_relacion, (identificador,)):
            raise HTTPException(status_code=400, detail=mensaje_relacion)
        await ejecutar_cambio(
            f"DELETE FROM dbo.{tabla} WHERE id=?", (identificador,)
        )
        return {"ok": True}

    crear.__name__ = f"crear_{tabla}"
    actualizar.__name__ = f"actualizar_{tabla}"
    eliminar.__name__ = f"eliminar_{tabla}"
    crear.__annotations__["entrada"] = modelo
    actualizar.__annotations__["entrada"] = modelo
    api.add_api_route(ruta, crear, methods=["POST"], response_model=modelo_respuesta)
    api.add_api_route(
        f"{ruta}/{{{nombre_parametro}}}",
        actualizar,
        methods=["PUT"],
        response_model=modelo_respuesta,
    )
    api.add_api_route(
        f"{ruta}/{{{nombre_parametro}}}",
        eliminar,
        methods=["DELETE"],
    )


registrar_rutas_catalogo(
    tabla="tipos_muestras",
    ruta="/tipos-muestras",
    nombre_parametro="tipo_id",
    modelo=TipoMuestraCreate,
    modelo_respuesta=TipoMuestra,
    campos_creacion=("numero", "nombre"),
    campos_actualizacion=("numero", "nombre"),
    clave_unica=("nombre",),
    mensaje_duplicado="Tipo de muestra ya existe.",
    mensaje_no_encontrado="Tipo de muestra no encontrado.",
    consulta_relacion="SELECT TOP 1 id FROM dbo.muestras WHERE tipo_muestra_id=?",
    mensaje_relacion="No se puede eliminar: tiene muestras registradas.",
)
registrar_rutas_catalogo(
    tabla="muestras",
    ruta="/muestras",
    nombre_parametro="muestra_id",
    modelo=MuestraCreate,
    modelo_respuesta=Muestra,
    campos_creacion=("numero", "nombre", "tipo_estudio", "tipo_muestra_id"),
    campos_actualizacion=("numero", "nombre"),
    clave_unica=("nombre",),
    mensaje_duplicado="Muestra ya existe.",
    mensaje_no_encontrado="Muestra no encontrada.",
    consulta_relacion="SELECT TOP 1 id FROM dbo.tarifas WHERE muestra_id=?",
    mensaje_relacion="No se puede eliminar: tiene tarifas registradas.",
    validar_relacion=("tipo_muestra_id", "tipos_muestras", "id"),
)
registrar_rutas_catalogo(
    tabla="tarifas",
    ruta="/tarifas",
    nombre_parametro="tarifa_id",
    modelo=TarifaCreate,
    modelo_respuesta=Tarifa,
    campos_creacion=(
        "nombre", "precio", "nombre_descuento", "monto_descuento", "muestra_id", "vigente"
    ),
    campos_actualizacion=(
        "nombre", "precio", "nombre_descuento", "monto_descuento", "vigente"
    ),
    clave_unica=("nombre", "precio"),
    mensaje_duplicado="Tarifa con el mismo precio ya existe.",
    mensaje_no_encontrado="Tarifa no encontrada.",
    consulta_relacion="SELECT TOP 1 codigo FROM dbo.estudios WHERE tarifa_id=?",
    mensaje_relacion="No se puede eliminar: tiene estudios registrados.",
    validar_relacion=("muestra_id", "muestras", "id"),
)
registrar_rutas_catalogo(
    tabla="centros_salud",
    ruta="/centros-salud",
    nombre_parametro="centro_id",
    modelo=CentroSaludCreate,
    modelo_respuesta=CentroSalud,
    campos_creacion=("nombre", "direccion", "telefono", "email"),
    campos_actualizacion=("nombre", "direccion", "telefono", "email"),
    clave_unica=("nombre",),
    mensaje_duplicado="Centro de salud ya existe.",
    mensaje_no_encontrado="Centro de salud no encontrado.",
    consulta_relacion="SELECT TOP 1 codigo FROM dbo.estudios WHERE centro_salud_id=?",
    mensaje_relacion="No se puede eliminar: tiene estudios registrados.",
)
registrar_rutas_catalogo(
    tabla="tipos_flora",
    ruta="/tipos-flora",
    nombre_parametro="tipo_id",
    modelo=TipoFloraMicrobianaCreate,
    modelo_respuesta=TipoFloraMicrobiana,
    campos_creacion=("tipo", "vigente"),
    campos_actualizacion=("tipo", "vigente"),
    clave_unica=("tipo",),
    mensaje_duplicado="Tipo de Flora ya existe.",
    mensaje_no_encontrado="Tipo de Flora no encontrada.",
    consulta_relacion=(
        "SELECT TOP 1 estudio_codigo FROM dbo.resultados_citologia "
        "WHERE flora_microbiana_id=?"
    ),
    mensaje_relacion=(
        "No se puede eliminar: está asignada a resultados de citología."
    ),
)
registrar_rutas_catalogo(
    tabla="diagnosticos",
    ruta="/diagnosticos",
    nombre_parametro="diag_id",
    modelo=DiagnosticoCreate,
    modelo_respuesta=Diagnostico,
    campos_creacion=("diagnostico", "vigente"),
    campos_actualizacion=("diagnostico", "vigente"),
    clave_unica=("diagnostico",),
    mensaje_duplicado="Diagnóstico ya existe.",
    mensaje_no_encontrado="Diagnóstico no encontrado.",
)
registrar_rutas_catalogo(
    tabla="bethesda",
    ruta="/bethesda",
    nombre_parametro="beth_id",
    modelo=BethesdaCreate,
    modelo_respuesta=Bethesda,
    campos_creacion=("tipo", "vigente"),
    campos_actualizacion=("tipo", "vigente"),
    clave_unica=("tipo",),
    mensaje_duplicado="Bethesda ya existe.",
    mensaje_no_encontrado="Bethesda no encontrado.",
)


@api.get("/pacientes")
async def listar_pacientes(
    search: Optional[str] = None,
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    condiciones = ""
    parametros: tuple[Any, ...] = ()
    if search:
        condiciones = (
            " WHERE LOWER(ci) LIKE LOWER(?) OR LOWER(apellido_paterno) LIKE LOWER(?) "
            "OR LOWER(apellido_materno) LIKE LOWER(?) OR LOWER(nombres) LIKE LOWER(?)"
        )
        patron = f"%{search}%"
        parametros = (patron, patron, patron, patron)
    return await obtener_pagina_sql(
        "dbo.pacientes" + condiciones,
        parametros,
        "apellido_paterno,apellido_materno,nombres",
        pag,
        tam,
    )


@api.post("/pacientes", response_model=Paciente)
async def crear_paciente(
    paciente: PacienteCreate,
    actual: dict = Depends(obtener_usuario_actual),
):
    if actual["rol"] not in {"Administrador", "Recepcionista"}:
        raise HTTPException(status_code=403, detail="No autorizado.")
    datos = _serializar_modelo(paciente)
    if await _existe("SELECT TOP 1 ci FROM dbo.pacientes WHERE ci=?", (datos["ci"],)):
        raise HTTPException(status_code=400, detail="Paciente ya existe.")
    consulta, parametros = _crear_insert("pacientes", datos)
    await ejecutar_cambio(consulta, parametros)
    return Paciente(**datos)


@api.put("/pacientes/{ci}", response_model=Paciente)
async def actualizar_paciente(
    ci: str,
    paciente: PacienteCreate,
    _: dict = Depends(requerir_roles("Administrador")),
):
    datos = _serializar_modelo(paciente)
    datos.pop("ci", None)
    consulta, parametros = _crear_update("pacientes", "ci", ci, datos)
    if await ejecutar_cambio(consulta, parametros) == 0:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    actualizado = await buscar_uno("SELECT * FROM dbo.pacientes WHERE ci=?", (ci,))
    return Paciente(**actualizado)


@api.patch("/pacientes/{ci}/telefono", response_model=Paciente)
async def actualizar_telefono_paciente(
    ci: str,
    datos: PacienteUpdate,
    _: dict = Depends(obtener_usuario_actual),
):
    if await ejecutar_cambio(
        "UPDATE dbo.pacientes SET telefono=? WHERE ci=?",
        (datos.telefono, ci),
    ) == 0:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    actualizado = await buscar_uno("SELECT * FROM dbo.pacientes WHERE ci=?", (ci,))
    return Paciente(**actualizado)


@api.delete("/pacientes/{ci}")
async def eliminar_paciente(
    ci: str, _: dict = Depends(requerir_roles("Administrador"))
):
    if not await _existe("SELECT ci FROM dbo.pacientes WHERE ci=?", (ci,)):
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    if await _existe(
        "SELECT TOP 1 codigo FROM dbo.estudios WHERE paciente_ci=?", (ci,)
    ):
        raise HTTPException(
            status_code=400,
            detail="No se puede eliminar: el paciente tiene estudios.",
        )
    await ejecutar_cambio("DELETE FROM dbo.pacientes WHERE ci=?", (ci,))
    return {"ok": True}


@api.get("/estudios")
async def listar_estudios(
    pag: int = Query(1, ge=1),
    tam: int = Query(20, ge=1, le=100),
    _: dict = Depends(obtener_usuario_actual),
):
    return await obtener_pagina_sql(
        "dbo.estudios",
        (),
        "fecha_recepcion DESC,codigo DESC",
        pag,
        tam,
    )


@api.get("/estudios/{codigo}")
async def obtener_estudio(codigo: str, _: dict = Depends(obtener_usuario_actual)):
    estudio = await buscar_uno(
        "SELECT * FROM dbo.estudios WHERE codigo=?", (codigo,)
    )
    if not estudio:
        raise HTTPException(status_code=404, detail="Estudio no encontrado.")
    paciente = await buscar_uno(
        "SELECT * FROM dbo.pacientes WHERE ci=?", (estudio["paciente_ci"],)
    )
    if not paciente:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    muestra = await buscar_uno(
        "SELECT * FROM dbo.muestras WHERE id=?", (estudio["muestra_id"],)
    )
    centro = await buscar_uno(
        "SELECT * FROM dbo.centros_salud WHERE id=?",
        (estudio["centro_salud_id"],),
    )
    if estudio["tipo_estudio"] == "Biopsia":
        resultado = await buscar_uno(
            "SELECT * FROM dbo.resultados_biopsia WHERE estudio_codigo=?",
            (codigo,),
        )
    else:
        resultado = await buscar_uno(
            "SELECT * FROM dbo.resultados_citologia WHERE estudio_codigo=?",
            (codigo,),
        )
    return {
        "estudio": estudio,
        "paciente": paciente,
        "muestra": muestra,
        "centro_salud": centro,
        "resultado": resultado,
    }


def _crear_codigo_estudio(tipo_estudio: str) -> str:
    return "B" if tipo_estudio == "Biopsia" else "C"


def _reservar_codigo_estudio(tipo_estudio: str, ahora: datetime) -> str:
    prefijo = _crear_codigo_estudio(tipo_estudio)
    anio = ahora.year
    conexion = _abrir_conexion()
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


@api.post("/estudios", response_model=Estudio)
async def crear_estudio(
    estudio: EstudioCreate, actual: dict = Depends(obtener_usuario_actual)
):
    if actual["rol"] not in {"Administrador", "Recepcionista"}:
        raise HTTPException(status_code=403, detail="No autorizado.")
    if not await _existe(
        "SELECT ci FROM dbo.pacientes WHERE ci=?", (estudio.paciente_ci,)
    ):
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")
    muestra = await buscar_uno(
        "SELECT id,tipo_estudio FROM dbo.muestras WHERE id=?",
        (estudio.muestra_id,),
    )
    if not muestra:
        raise HTTPException(status_code=404, detail="Muestra no encontrada.")
    tarifa = await buscar_uno(
        "SELECT id,muestra_id FROM dbo.tarifas WHERE id=?", (estudio.tarifa_id,)
    )
    if not tarifa or tarifa["muestra_id"] != estudio.muestra_id:
        raise HTTPException(
            status_code=400, detail="La tarifa no corresponde a la muestra."
        )
    if not await _existe(
        "SELECT id FROM dbo.centros_salud WHERE id=?",
        (estudio.centro_salud_id,),
    ):
        raise HTTPException(
            status_code=404, detail="Centro de salud no encontrado."
        )
    if muestra["tipo_estudio"] != estudio.tipo_estudio:
        raise HTTPException(
            status_code=400,
            detail="El tipo de estudio no corresponde a la muestra.",
        )
    if estudio.cantidad < 1:
        raise HTTPException(status_code=422, detail="cantidad debe ser mayor que cero.")
    ahora = datetime.now(timezone.utc)
    codigo = await asyncio.to_thread(
        _reservar_codigo_estudio, estudio.tipo_estudio, ahora
    )
    datos = _serializar_modelo(estudio)
    datos.update(
        {
            "codigo": codigo,
            "fecha_recepcion": ahora.date().isoformat(),
            "hora_recepcion": ahora.time().replace(microsecond=0).isoformat(),
        }
    )
    columnas = (
        "codigo", "tipo_estudio", "paciente_ci", "muestra_id", "tarifa_id",
        "cantidad", "precio_final", "medico_solicitante", "centro_salud_id",
        "cod_factura_centro", "fecha_recepcion", "hora_recepcion",
    )
    consulta, parametros = _crear_insert(
        "estudios", {campo: datos[campo] for campo in columnas}
    )
    await ejecutar_cambio(consulta, parametros)
    return Estudio(**datos)


@api.post(
    "/resultados/biopsia",
    response_model=ResultadoBiopsia,
)
async def crear_resultado_biopsia(
    resultado: ResultadoBiopsiaCreate,
    actual: dict = Depends(obtener_usuario_actual),
):
    if actual["rol"] not in {"Medico", "Administrador"}:
        raise HTTPException(status_code=403, detail="No autorizado.")
    estudio = await buscar_uno(
        "SELECT tipo_estudio FROM dbo.estudios WHERE codigo=?",
        (resultado.estudio_codigo,),
    )
    if not estudio:
        raise HTTPException(status_code=404, detail="Estudio no encontrado.")
    if estudio["tipo_estudio"] != "Biopsia":
        raise HTTPException(status_code=400, detail="El estudio no es una biopsia.")
    if await _existe(
        "SELECT estudio_codigo FROM dbo.resultados_biopsia WHERE estudio_codigo=?",
        (resultado.estudio_codigo,),
    ):
        raise HTTPException(status_code=400, detail="Resultado ya existe.")
    ahora = datetime.now(timezone.utc)
    datos = _serializar_modelo(resultado)
    datos.update(
        {
            "fecha_llenado": ahora.date().isoformat(),
            "hora_llenado": ahora.time().replace(microsecond=0).isoformat(),
            "usuario_id": actual["id"],
            "finalizado": False,
        }
    )
    consulta, parametros = _crear_insert("resultados_biopsia", datos)
    await ejecutar_cambio(consulta, parametros)
    return ResultadoBiopsia(**datos)


@api.put(
    "/resultados/biopsia/{estudio_codigo}",
    response_model=ResultadoBiopsia,
)
async def actualizar_resultado_biopsia(
    estudio_codigo: str,
    resultado: ResultadoBiopsiaCreate,
    actual: dict = Depends(obtener_usuario_actual),
):
    if actual["rol"] not in {"Medico", "Administrador"}:
        raise HTTPException(status_code=403, detail="No autorizado.")
    existente = await buscar_uno(
        "SELECT finalizado FROM dbo.resultados_biopsia WHERE estudio_codigo=?",
        (estudio_codigo,),
    )
    if existente and existente["finalizado"]:
        raise HTTPException(
            status_code=400,
            detail="El resultado ya fue finalizado y no puede ser editado.",
        )
    ahora = datetime.now(timezone.utc)
    datos = _serializar_modelo(resultado)
    datos.update(
        {
            "fecha_llenado": ahora.date().isoformat(),
            "hora_llenado": ahora.time().replace(microsecond=0).isoformat(),
            "usuario_id": actual["id"],
        }
    )
    datos.pop("estudio_codigo", None)
    consulta, parametros = _crear_update(
        "resultados_biopsia", "estudio_codigo", estudio_codigo, datos
    )
    if await ejecutar_cambio(consulta, parametros) == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
    actualizado = await buscar_uno(
        "SELECT * FROM dbo.resultados_biopsia WHERE estudio_codigo=?",
        (estudio_codigo,),
    )
    return ResultadoBiopsia(**actualizado)


@api.put("/resultados/biopsia/{estudio_codigo}/finalizar")
async def finalizar_resultado_biopsia(
    estudio_codigo: str,
    _: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    if await ejecutar_cambio(
        "UPDATE dbo.resultados_biopsia SET finalizado=1 WHERE estudio_codigo=?",
        (estudio_codigo,),
    ) == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
    resultado = await buscar_uno(
        "SELECT * FROM dbo.resultados_biopsia WHERE estudio_codigo=?",
        (estudio_codigo,),
    )
    return ResultadoBiopsia(**resultado)


@api.post(
    "/resultados/citologia",
    response_model=ResultadoCitologia,
)
async def crear_resultado_citologia(
    resultado: ResultadoCitologiaCreate,
    actual: dict = Depends(obtener_usuario_actual),
):
    if actual["rol"] not in {"Medico", "Administrador"}:
        raise HTTPException(status_code=403, detail="No autorizado.")
    estudio = await buscar_uno(
        "SELECT tipo_estudio FROM dbo.estudios WHERE codigo=?",
        (resultado.estudio_codigo,),
    )
    if not estudio:
        raise HTTPException(status_code=404, detail="Estudio no encontrado.")
    if estudio["tipo_estudio"] != "Citologia":
        raise HTTPException(status_code=400, detail="El estudio no es una citología.")
    if not await _existe(
        "SELECT id FROM dbo.tipos_flora WHERE id=?",
        (resultado.flora_microbiana_id,),
    ):
        raise HTTPException(status_code=404, detail="Tipo de flora no encontrado.")
    if await _existe(
        "SELECT estudio_codigo FROM dbo.resultados_citologia WHERE estudio_codigo=?",
        (resultado.estudio_codigo,),
    ):
        raise HTTPException(status_code=400, detail="Resultado ya existe")
    ahora = datetime.now(timezone.utc)
    datos = _serializar_modelo(resultado)
    datos.update(
        {
            "fecha_llenado": ahora.date().isoformat(),
            "hora_llenado": ahora.time().replace(microsecond=0).isoformat(),
            "usuario_id": actual["id"],
            "finalizado": False,
        }
    )
    consulta, parametros = _crear_insert("resultados_citologia", datos)
    await ejecutar_cambio(consulta, parametros)
    return ResultadoCitologia(**resultado.model_dump(), **{
        "fecha_llenado": datos["fecha_llenado"],
        "hora_llenado": datos["hora_llenado"],
        "usuario_id": datos["usuario_id"],
        "finalizado": False,
    })


@api.put(
    "/resultados/citologia/{estudio_codigo}",
    response_model=ResultadoCitologia,
)
async def actualizar_resultado_citologia(
    estudio_codigo: str,
    resultado: ResultadoCitologiaCreate,
    actual: dict = Depends(obtener_usuario_actual),
):
    if actual["rol"] not in {"Medico", "Administrador"}:
        raise HTTPException(status_code=403, detail="No autorizado")
    existente = await buscar_uno(
        "SELECT finalizado FROM dbo.resultados_citologia WHERE estudio_codigo=?",
        (estudio_codigo,),
    )
    if existente and existente["finalizado"]:
        raise HTTPException(
            status_code=400,
            detail="El resultado ya fue finalizado y no puede ser editado.",
        )
    ahora = datetime.now(timezone.utc)
    datos = _serializar_modelo(resultado)
    datos.update(
        {
            "fecha_llenado": ahora.date().isoformat(),
            "hora_llenado": ahora.time().replace(microsecond=0).isoformat(),
            "usuario_id": actual["id"],
        }
    )
    datos.pop("estudio_codigo", None)
    consulta, parametros = _crear_update(
        "resultados_citologia", "estudio_codigo", estudio_codigo, datos
    )
    if await ejecutar_cambio(consulta, parametros) == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
    actualizado = await buscar_uno(
        "SELECT * FROM dbo.resultados_citologia WHERE estudio_codigo=?",
        (estudio_codigo,),
    )
    return ResultadoCitologia(**actualizado)


@api.put("/resultados/citologia/{estudio_codigo}/finalizar")
async def finalizar_resultado_citologia(
    estudio_codigo: str,
    _: dict = Depends(requerir_roles("Medico", "Administrador")),
):
    if await ejecutar_cambio(
        "UPDATE dbo.resultados_citologia SET finalizado=1 WHERE estudio_codigo=?",
        (estudio_codigo,),
    ) == 0:
        raise HTTPException(status_code=404, detail="Resultado no encontrado.")
    resultado = await buscar_uno(
        "SELECT * FROM dbo.resultados_citologia WHERE estudio_codigo=?",
        (estudio_codigo,),
    )
    return ResultadoCitologia(**resultado)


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


def _calcular_totales_reporte(registros: list[dict]) -> dict:
    citologias = [
        registro for registro in registros if registro["tipo_estudio"] == "Citologia"
    ]
    biopsias = [
        registro for registro in registros if registro["tipo_estudio"] == "Biopsia"
    ]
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


@api.get("/reportes/registradores")
async def listar_registradores_reporte(
    actual: dict = Depends(obtener_usuario_actual),
):
    if actual["rol"] not in {"Estadistica", "Administrador"}:
        raise HTTPException(status_code=403, detail="No autorizado.")
    return await buscar_todos(
        "SELECT DISTINCT u.id,u.nombre,u.rol FROM dbo.usuarios u "
        "INNER JOIN ("
        "SELECT usuario_id FROM dbo.resultados_biopsia "
        "UNION SELECT usuario_id FROM dbo.resultados_citologia"
        ") r ON r.usuario_id=u.id ORDER BY u.nombre",
        (),
    )


@api.get("/reportes")
async def generar_reporte(
    periodo: Literal["diario", "semanal", "mensual", "rango"] = "diario",
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    centro_salud_id: Optional[str] = None,
    tipo_estudio: Optional[Literal["Biopsia", "Citologia"]] = None,
    registrador_id: Optional[str] = None,
    actual: dict = Depends(obtener_usuario_actual),
):
    if actual["rol"] not in {"Estadistica", "Administrador"}:
        raise HTTPException(status_code=403, detail="No autorizado.")
    inicio, fin = _obtener_rango_reporte(periodo, desde, hasta)
    condiciones = ["e.fecha_recepcion BETWEEN ? AND ?"]
    parametros: list[Any] = [inicio.isoformat(), fin.isoformat()]
    if centro_salud_id:
        try:
            centro_id_sql = int(centro_salud_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Centro de salud inválido.")
        condiciones.append("e.centro_salud_id=?")
        parametros.append(centro_id_sql)
    if tipo_estudio:
        condiciones.append("e.tipo_estudio=?")
        parametros.append(tipo_estudio)
    if registrador_id:
        try:
            registrador_id_sql = int(registrador_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Registrador inválido.")
        condiciones.append("u.id=?")
        parametros.append(registrador_id_sql)
    filas = await buscar_todos(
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
        "WHERE "
        + " AND ".join(condiciones)
        + " ORDER BY e.fecha_recepcion,e.codigo",
        tuple(parametros),
    )
    centro = (
        await buscar_uno(
            "SELECT nombre FROM dbo.centros_salud WHERE id=?",
            (int(centro_salud_id),),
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
        identificador_registrador = fila.get("registrador_id")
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
                "registrador_id": (
                    str(identificador_registrador)
                    if identificador_registrador is not None
                    else None
                ),
                "registrador_nombre": fila.get("registrador_nombre"),
                "resultado_finalizado": bool(fila.get("resultado_finalizado")),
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
        "centro_salud_nombre": centro.get("nombre")
        if centro
        else ("Todos los centros de salud" if not centro_salud_id else centro_salud_id),
        "tipo_estudio": tipo_estudio,
        "registrador_id": registrador_id,
        "estudios": registros,
        "citologias": citologias,
        "biopsias": biopsias,
        "totales": _calcular_totales_reporte(registros),
    }


@api.get("/reportes/estadistica")
async def reporte_estadistica(
    filtro: str,
    centro_salud_codigo: str,
    fecha: str | None = None,
    mes: int | None = None,
    anio: int | None = None,
    fecha_inicio: str | None = None,
    fecha_fin: str | None = None,
    actual: dict = Depends(obtener_usuario_actual),
):
    if actual["rol"] not in {"Estadistica", "Administrador"}:
        raise HTTPException(status_code=403, detail="No autorizado")
    condiciones = ["e.centro_salud_id=?"]
    parametros: list[Any] = [centro_salud_codigo]
    if filtro == "hoy":
        condiciones.append("e.fecha_recepcion=?")
        parametros.append(datetime.now(timezone.utc).date().isoformat())
    elif filtro == "dia" and fecha:
        condiciones.append("e.fecha_recepcion=?")
        parametros.append(fecha)
    elif filtro == "mes" and mes and anio:
        condiciones.append("YEAR(e.fecha_recepcion)=? AND MONTH(e.fecha_recepcion)=?")
        parametros.extend((anio, mes))
    elif filtro == "rango" and fecha_inicio and fecha_fin:
        condiciones.append("e.fecha_recepcion BETWEEN ? AND ?")
        parametros.extend((fecha_inicio, fecha_fin))
    else:
        raise HTTPException(status_code=400, detail="Filtro invalido")
    filas = await buscar_todos(
        "SELECT e.codigo,e.fecha_recepcion,e.tipo_estudio,e.cod_factura_centro,"
        "e.cantidad,COALESCE(t.precio,0) AS precio,p.apellido_paterno,"
        "p.apellido_materno,p.nombres,m.nombre AS nombre_muestra "
        "FROM dbo.estudios e "
        "LEFT JOIN dbo.pacientes p ON p.ci=e.paciente_ci "
        "LEFT JOIN dbo.muestras m ON m.id=e.muestra_id "
        "LEFT JOIN dbo.tarifas t ON t.id=e.tarifa_id WHERE "
        + " AND ".join(condiciones)
        + " ORDER BY e.fecha_recepcion,e.codigo",
        tuple(parametros),
    )
    centro = await buscar_uno(
        "SELECT nombre FROM dbo.centros_salud WHERE id=?",
        (centro_salud_codigo,),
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
        "total_citologias": sum(item["total"] for item in citologias),
        "total_biopsias": sum(item["total"] for item in biopsias),
    }


@app.on_event("startup")
async def inicializar_administrador():
    existente = await buscar_uno(
        "SELECT id,email,nombre,rol,password_hash,created_at,cu "
        "FROM dbo.usuarios WHERE email=?",
        (CORREO_ADMIN,),
    )
    if existente is None:
        await ejecutar_cambio(
            "INSERT INTO dbo.usuarios(email,nombre,rol,password_hash) "
            "VALUES(?,?,?,?)",
            (
                CORREO_ADMIN,
                NOMBRE_ADMIN,
                "Administrador",
                hash_password(CLAVE_ADMIN),
            ),
        )
        REGISTRO.info("Se creó el usuario administrador inicial.")
    elif not verificar_password(CLAVE_ADMIN, existente["password_hash"]):
        await ejecutar_cambio(
            "UPDATE dbo.usuarios SET password_hash=? WHERE id=?",
            (hash_password(CLAVE_ADMIN), existente["id"]),
        )
        REGISTRO.info("Se sincronizó la clave del administrador con ADMIN_PASSWORD.")


api_router = api
app.include_router(api_router)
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
        REGISTRO.exception("Error interno en la solicitud SQL.")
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
