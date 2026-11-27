"""Adaptador SQL Server con una interfaz compatible con las consultas del backend."""

from __future__ import annotations

import asyncio
import json
import os
import re
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Any

TABLAS = {
    "usuarios": (
        "id", "email", "nombre", "rol", "password_hash", "created_at", "cu",
    ),
    "tipos_muestras": ("id", "numero", "nombre"),
    "muestras": ("id", "numero", "nombre", "tipo_estudio", "tipo_muestra_id"),
    "tarifas": (
        "id", "nombre", "precio", "nombre_descuento", "monto_descuento",
        "muestra_id", "vigente",
    ),
    "centros_salud": ("id", "nombre", "direccion", "telefono", "email"),
    "pacientes": (
        "ci", "apellido_paterno", "apellido_materno", "nombres", "sexo",
        "fecha_nacimiento", "direccion", "telefono",
    ),
    "tipos_flora": ("id", "tipo", "vigente"),
    "diagnosticos": ("id", "diagnostico", "vigente"),
    "bethesda": ("id", "tipo", "vigente"),
    "estudios": (
        "codigo", "tipo_estudio", "paciente_ci", "muestra_id", "tarifa_id",
        "cantidad", "precio_final", "medico_solicitante", "centro_salud_id",
        "cod_factura_centro", "fecha_recepcion", "hora_recepcion",
    ),
    "resultados_biopsia": (
        "estudio_codigo", "material", "diagnostico_clinico",
        "examen_macroscopico", "examen_microscopico", "diagnostico",
        "sugerencias", "fecha_llenado", "hora_llenado", "usuario_id",
        "finalizado",
    ),
    "resultados_citologia": (
        "estudio_codigo", "resultado_muestra", "causa_insatisfactorio",
        "diagnostico_clinico", "bethesda", "flora_microbiana_id", "diagnostico",
        "sugerencias", "fecha_llenado", "hora_llenado", "usuario_id",
        "finalizado",
    ),
}


@dataclass
class ResultadoSQL:
    matched_count: int
    deleted_count: int = 0


def _normalizar_valor(valor: Any) -> Any:
    if isinstance(valor, (datetime, date, time)):
        return valor.isoformat()
    return valor


def _crear_cadena_conexion(version_sql: str) -> str:
    cadena = os.getenv("SQLSERVER_CONNECTION_STRING")
    if cadena:
        return cadena

    controlador_predeterminado = (
        "{ODBC Driver 17 for SQL Server}"
        if version_sql == "2012"
        else "{ODBC Driver 18 for SQL Server}"
    )
    controlador = os.getenv("SQLSERVER_DRIVER", controlador_predeterminado)
    servidor = os.getenv("SQLSERVER_HOST", "localhost")
    base_datos = os.getenv("SQLSERVER_DATABASE", "PatologiaDB")
    confiar_certificado = os.getenv("SQLSERVER_TRUST_SERVER_CERTIFICATE", "yes")
    autenticar_integrada = os.getenv("SQLSERVER_TRUSTED_AUTH", "").lower() in {
        "1", "true", "yes", "si",
    }

    def proteger_valor(valor):
        texto = str(valor)
        if texto.startswith("{") and texto.endswith("}"):
            texto = texto[1:-1].replace("}}", "}")
        return "{" + texto.replace("}", "}}") + "}"

    partes = [
        f"DRIVER={proteger_valor(controlador)}",
        f"SERVER={proteger_valor(servidor)}",
        f"DATABASE={proteger_valor(base_datos)}",
        f"TrustServerCertificate={confiar_certificado}",
    ]
    if autenticar_integrada:
        partes.append("Trusted_Connection=yes")
    else:
        usuario = os.getenv("SQLSERVER_USER")
        contrasena = os.getenv("SQLSERVER_PASSWORD")
        if not usuario or not contrasena:
            raise RuntimeError(
                "Configure SQLSERVER_CONNECTION_STRING o SQLSERVER_USER y "
                "SQLSERVER_PASSWORD para conectar con SQL Server."
            )
        partes.extend(
            (
                f"UID={proteger_valor(usuario)}",
                f"PWD={proteger_valor(contrasena)}",
            )
        )
    return ";".join(partes)


def _cargar_controlador():
    try:
        import pyodbc
    except ImportError as error:
        raise RuntimeError(
            "Falta pyodbc. Instale backend/requirements-sql.txt y el controlador "
            "ODBC de Microsoft en esta computadora."
        ) from error
    return pyodbc


def _conectar(version_sql: str):
    controlador = _cargar_controlador()
    tiempo_espera = int(os.getenv("SQLSERVER_CONNECT_TIMEOUT", "10"))
    return controlador.connect(
        _crear_cadena_conexion(version_sql),
        timeout=tiempo_espera,
        autocommit=False,
    )


def _crear_filtro(filtro: dict[str, Any], columnas: tuple[str, ...]):
    clausulas: list[str] = []
    parametros: list[Any] = []

    for campo, valor in (filtro or {}).items():
        if campo == "$or":
            if not valor:
                raise ValueError("El filtro $or no puede estar vacío.")
            alternativas = []
            for alternativa in valor:
                texto, valores = _crear_filtro(alternativa, columnas)
                alternativas.append(f"({texto})")
                parametros.extend(valores)
            clausulas.append("(" + " OR ".join(alternativas) + ")")
            continue

        if campo not in columnas:
            raise ValueError(f"Columna no permitida en filtro: {campo}")

        if isinstance(valor, dict):
            if "$regex" in valor:
                patron = str(valor["$regex"])
                desde_inicio = patron.startswith("^")
                hasta_final = patron.endswith("$")
                patron_sql = re.sub(
                    r"\.\*", "%", patron[int(desde_inicio) : len(patron) - int(hasta_final)]
                )
                if not desde_inicio:
                    patron_sql = "%" + patron_sql
                if not hasta_final:
                    patron_sql += "%"
                expresion = (
                    f"CONVERT(nvarchar(30), [{campo}], 23)"
                    if campo.startswith("fecha_")
                    else f"[{campo}]"
                )
                clausulas.append(f"LOWER({expresion}) LIKE LOWER(?)")
                parametros.append(patron_sql)
            else:
                reconocido = False
                for operador, comparador in (
                    ("$gte", ">="), ("$lte", "<="), ("$gt", ">"), ("$lt", "<"),
                ):
                    if operador in valor:
                        reconocido = True
                        clausulas.append(f"[{campo}] {comparador} ?")
                        parametros.append(valor[operador])
                if not reconocido:
                    raise ValueError(f"Operador de filtro no compatible: {campo}")
        elif valor is None:
            clausulas.append(f"[{campo}] IS NULL")
        else:
            clausulas.append(f"[{campo}] = ?")
            parametros.append(valor)

    return (" AND ".join(clausulas) or "1=1"), parametros


def _aplicar_proyeccion(registro: dict[str, Any], proyeccion: dict[str, Any] | None):
    if not proyeccion:
        return registro

    incluidos = [
        campo for campo, valor in proyeccion.items()
        if campo != "_id" and valor == 1
    ]
    if incluidos:
        return {campo: registro[campo] for campo in incluidos if campo in registro}

    excluidos = {
        campo for campo, valor in proyeccion.items()
        if campo != "_id" and valor == 0
    }
    return {campo: valor for campo, valor in registro.items() if campo not in excluidos}


def _leer_registros(
    version_sql: str,
    tabla: str,
    columnas: tuple[str, ...],
    filtro: dict[str, Any],
    proyeccion: dict[str, Any] | None,
    orden: list[tuple[str, int]],
    desplazamiento: int,
    limite: int | None,
    primero: bool = False,
):
    clausula, parametros = _crear_filtro(filtro, columnas)
    columnas_sql = ", ".join(f"[{campo}]" for campo in columnas)
    if primero:
        consulta = f"SELECT TOP (1) {columnas_sql} FROM dbo.[{tabla}] WHERE {clausula}"
    else:
        consulta = f"SELECT {columnas_sql} FROM dbo.[{tabla}] WHERE {clausula}"

    if orden:
        orden_sql = []
        for campo, direccion in orden:
            if campo not in columnas:
                raise ValueError(f"Columna no permitida para ordenar: {campo}")
            orden_sql.append(f"[{campo}] {'DESC' if direccion < 0 else 'ASC'}")
        consulta += " ORDER BY " + ", ".join(orden_sql)
    elif not primero:
        consulta += " ORDER BY (SELECT NULL)"

    if not primero and limite is not None:
        consulta += " OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
        parametros.extend((desplazamiento, limite))
    elif not primero and desplazamiento:
        consulta += " OFFSET ? ROWS"
        parametros.append(desplazamiento)

    conexion = _conectar(version_sql)
    try:
        cursor = conexion.cursor()
        cursor.execute(consulta, parametros)
        nombres = [columna[0] for columna in cursor.description or []]
        registros = [
            {
                nombre: _normalizar_valor(valor)
                for nombre, valor in zip(nombres, fila)
            }
            for fila in cursor.fetchall()
        ]
        if tabla == "resultados_citologia":
            for registro in registros:
                bethesda = registro.get("bethesda")
                if isinstance(bethesda, str):
                    try:
                        registro["bethesda"] = json.loads(bethesda)
                    except json.JSONDecodeError:
                        registro["bethesda"] = []
        return [_aplicar_proyeccion(registro, proyeccion) for registro in registros]
    finally:
        conexion.close()


class CursorSQL:
    def __init__(self, coleccion, filtro, proyeccion):
        self.coleccion = coleccion
        self.filtro = filtro or {}
        self.proyeccion = proyeccion
        self.orden: list[tuple[str, int]] = []
        self.desplazamiento = 0
        self.limite: int | None = None

    def sort(self, campo, direccion=None):
        if isinstance(campo, list):
            self.orden = [(nombre, sentido) for nombre, sentido in campo]
        else:
            self.orden = [(campo, direccion or 1)]
        return self

    def skip(self, cantidad):
        self.desplazamiento = max(0, int(cantidad))
        return self

    def limit(self, cantidad):
        self.limite = max(0, int(cantidad))
        return self

    async def to_list(self, length=None):
        limite = self.limite if self.limite is not None else length
        return await asyncio.to_thread(
            _leer_registros,
            self.coleccion.base.version_sql,
            self.coleccion.nombre,
            self.coleccion.columnas,
            self.filtro,
            self.proyeccion,
            self.orden,
            self.desplazamiento,
            limite,
        )


class ColeccionSQL:
    def __init__(self, base, nombre):
        self.base = base
        self.nombre = nombre
        self.columnas = TABLAS[nombre]

    def find(self, filtro=None, proyeccion=None):
        return CursorSQL(self, filtro, proyeccion)

    async def find_one(self, filtro=None, proyeccion=None, sort=None):
        if isinstance(sort, list):
            orden = sort
        elif sort:
            orden = [sort]
        else:
            orden = []
        resultados = await asyncio.to_thread(
            _leer_registros,
            self.base.version_sql,
            self.nombre,
            self.columnas,
            filtro or {},
            proyeccion,
            orden,
            0,
            1,
            True,
        )
        return resultados[0] if resultados else None

    async def count_documents(self, filtro=None):
        clausula, parametros = _crear_filtro(filtro or {}, self.columnas)
        return await asyncio.to_thread(
            self.base.contar, self.nombre, clausula, parametros
        )

    async def insert_one(self, documento):
        datos = dict(documento)
        if self.nombre == "resultados_citologia" and isinstance(datos.get("bethesda"), list):
            datos["bethesda"] = json.dumps(datos["bethesda"], ensure_ascii=False)
        campos = [campo for campo in datos if campo in self.columnas]
        if not campos:
            raise ValueError(f"No hay columnas válidas para insertar en {self.nombre}.")
        columnas_sql = ", ".join(f"[{campo}]" for campo in campos)
        marcas = ", ".join("?" for _ in campos)
        valores = [datos[campo] for campo in campos]
        await asyncio.to_thread(
            self.base.escribir,
            f"INSERT INTO dbo.[{self.nombre}] ({columnas_sql}) VALUES ({marcas})",
            valores,
        )
        return ResultadoSQL(matched_count=1)

    async def update_one(self, filtro, cambios):
        datos = cambios.get("$set", {})
        if self.nombre == "resultados_citologia" and isinstance(datos.get("bethesda"), list):
            datos = dict(datos)
            datos["bethesda"] = json.dumps(datos["bethesda"], ensure_ascii=False)
        campos = [campo for campo in datos if campo in self.columnas]
        if not campos:
            return ResultadoSQL(matched_count=0)
        clausula, parametros_filtro = _crear_filtro(filtro or {}, self.columnas)
        asignaciones = ", ".join(f"[{campo}] = ?" for campo in campos)
        parametros = [datos[campo] for campo in campos] + parametros_filtro
        filas = await asyncio.to_thread(
            self.base.escribir,
            f"UPDATE dbo.[{self.nombre}] SET {asignaciones} WHERE {clausula}",
            parametros,
        )
        return ResultadoSQL(matched_count=filas)

    async def delete_one(self, filtro):
        clausula, parametros = _crear_filtro(filtro or {}, self.columnas)
        filas = await asyncio.to_thread(
            self.base.escribir,
            f"DELETE TOP (1) FROM dbo.[{self.nombre}] WHERE {clausula}",
            parametros,
        )
        return ResultadoSQL(matched_count=filas, deleted_count=filas)


class BaseDatosSQL:
    def __init__(self, version_sql: str):
        self.version_sql = version_sql
        self._colecciones = {
            nombre: ColeccionSQL(self, nombre)
            for nombre in TABLAS
        }

    def __getattr__(self, nombre):
        if nombre in self._colecciones:
            return self._colecciones[nombre]
        raise AttributeError(nombre)

    def __getitem__(self, nombre):
        return getattr(self, nombre)

    def contar(self, tabla, clausula, parametros):
        conexion = _conectar(self.version_sql)
        try:
            cursor = conexion.cursor()
            cursor.execute(
                f"SELECT COUNT_BIG(1) FROM dbo.[{tabla}] WHERE {clausula}",
                parametros,
            )
            return int(cursor.fetchone()[0])
        finally:
            conexion.close()

    def escribir(self, consulta, parametros):
        conexion = _conectar(self.version_sql)
        try:
            cursor = conexion.cursor()
            cursor.execute(consulta, parametros)
            filas = max(0, cursor.rowcount)
            conexion.commit()
            return filas
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    async def validar_esquema(self):
        await asyncio.to_thread(self._validar_esquema)

    def _validar_esquema(self):
        esperado = {nombre: set(columnas) for nombre, columnas in TABLAS.items()}
        esperado["contadores_estudios"] = {
            "tipo_estudio", "anio", "siguiente_numero",
        }
        parametros = [
            valor
            for tabla, columnas in esperado.items()
            for valor in (tabla, *sorted(columnas))
        ]
        condiciones = " OR ".join(
            "(t.name=? AND c.name IN (" + ",".join("?" for _ in columnas) + "))"
            for tabla, columnas in esperado.items()
        )
        consulta = (
            "SELECT t.name, c.name FROM sys.tables t "
            "JOIN sys.schemas s ON s.schema_id=t.schema_id "
            "JOIN sys.columns c ON c.object_id=t.object_id "
            "WHERE s.name=N'dbo' AND (" + condiciones + ")"
        )
        conexion = _conectar(self.version_sql)
        try:
            cursor = conexion.cursor()
            cursor.execute(consulta, parametros)
            presentes: dict[str, set[str]] = {}
            for nombre_tabla, nombre_columna in cursor.fetchall():
                presentes.setdefault(nombre_tabla, set()).add(nombre_columna)
        finally:
            conexion.close()

        faltantes = []
        for tabla, columnas in esperado.items():
            sin_tabla = columnas - presentes.get(tabla, set())
            if sin_tabla:
                faltantes.append(
                    f"{tabla} ({', '.join(sorted(sin_tabla))})"
                )
        if faltantes:
            raise RuntimeError(
                "Falta crear o completar el esquema de patología. Ejecute "
                "backend/TablasPatologia.sql localmente. Elementos faltantes: "
                + "; ".join(faltantes)
            )

    async def generar_codigo_estudio(self, tipo_estudio: str) -> str:
        return await asyncio.to_thread(self._generar_codigo_estudio, tipo_estudio)

    def _generar_codigo_estudio(self, tipo_estudio: str) -> str:
        anio = datetime.utcnow().year
        prefijo = "B" if tipo_estudio == "Biopsia" else "C"
        conexion = _conectar(self.version_sql)
        try:
            cursor = conexion.cursor()
            cursor.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
            cursor.execute("BEGIN TRANSACTION")
            cursor.execute(
                "SELECT siguiente_numero FROM dbo.contadores_estudios "
                "WITH (UPDLOCK, HOLDLOCK) WHERE tipo_estudio=? AND anio=?",
                (tipo_estudio, anio),
            )
            fila = cursor.fetchone()
            if fila is None:
                cursor.execute(
                    "SELECT codigo FROM dbo.estudios WITH (UPDLOCK, HOLDLOCK) "
                    "WHERE tipo_estudio=? AND codigo LIKE ?",
                    (tipo_estudio, f"{prefijo}-%-{anio}"),
                )
                codigos = [fila_estudio[0] for fila_estudio in cursor.fetchall()]
                numeros = []
                for codigo in codigos:
                    partes = str(codigo).split("-")
                    if len(partes) == 3 and partes[0] == prefijo:
                        try:
                            numeros.append(int(partes[1]))
                        except ValueError:
                            continue
                siguiente = max(numeros, default=0) + 1
                cursor.execute(
                    "INSERT INTO dbo.contadores_estudios "
                    "(tipo_estudio, anio, siguiente_numero) VALUES (?, ?, ?)",
                    (tipo_estudio, anio, siguiente + 1),
                )
            else:
                siguiente = int(fila[0])
                cursor.execute(
                    "UPDATE dbo.contadores_estudios SET siguiente_numero=? "
                    "WHERE tipo_estudio=? AND anio=?",
                    (siguiente + 1, tipo_estudio, anio),
                )
            conexion.commit()
            return f"{prefijo}-{siguiente:04d}-{anio}"
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def close(self):
        return None
