import ast
import os
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from fastapi import HTTPException

os.environ.setdefault("JWT_SECRET", "valor-de-prueba-no-secreto")
os.environ.setdefault("ADMIN_EMAIL", "admin@example.invalid")
os.environ.setdefault("ADMIN_PASSWORD", "valor-de-prueba-no-secreto")
os.environ.setdefault("ADMIN_NAME", "Administrador de prueba")

from backend import serverSQL, serverSQL2012


RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
VERBOS_API = {"GET", "POST", "PUT", "PATCH", "DELETE"}


def obtener_rutas_mongo() -> set[tuple[str, str]]:
    archivo = RAIZ_PROYECTO / "backend" / "server.py"
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    rutas = set()
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorador in nodo.decorator_list:
            if (
                isinstance(decorador, ast.Call)
                and isinstance(decorador.func, ast.Attribute)
                and decorador.func.attr.upper() in VERBOS_API
            ):
                ruta = ast.literal_eval(decorador.args[0])
                rutas.add((decorador.func.attr.upper(), f"/api{ruta}"))
    return rutas


class PruebasContratoSQL(unittest.TestCase):
    def test_rutas_sql_y_mongo_tienen_los_mismos_metodos_y_caminos(self):
        rutas_mongo = obtener_rutas_mongo()
        for backend in (serverSQL, serverSQL2012):
            rutas_sql = {
                (metodo, ruta.path)
                for ruta in backend.app.routes
                if ruta.path.startswith("/api/")
                for metodo in ruta.methods or set()
                if metodo in VERBOS_API
            }
            self.assertEqual(rutas_sql, rutas_mongo)

    def test_endpoints_catalogo_exponen_esquema_de_solicitud(self):
        for backend in (serverSQL, serverSQL2012):
            esquema = backend.app.openapi()
            self.assertIn("requestBody", esquema["paths"]["/api/muestras"]["post"])
            self.assertIn(
                "requestBody",
                esquema["paths"]["/api/tarifas/{tarifa_id}"]["put"],
            )

    def test_reportes_tienen_las_mismas_rutas_y_filtros_en_backends_sql(self):
        for backend in (serverSQL, serverSQL2012):
            esquema = backend.app.openapi()
            self.assertIn("/api/reportes", esquema["paths"])
            self.assertIn("/api/reportes/registradores", esquema["paths"])
            parametros = {
                parametro["name"]
                for parametro in esquema["paths"]["/api/reportes"]["get"][
                    "parameters"
                ]
            }
            self.assertTrue(
                {
                    "periodo",
                    "desde",
                    "hasta",
                    "centro_salud_id",
                    "tipo_estudio",
                    "registrador_id",
                }.issubset(parametros)
            )

    def test_rango_de_fechas_del_reporte_valida_entradas(self):
        for backend in (serverSQL, serverSQL2012):
            self.assertEqual(
                backend._obtener_rango_reporte(
                    "rango", "2026-12-01", "2026-12-07"
                ),
                (date(2026, 12, 1), date(2026, 12, 7)),
            )
            with self.assertRaises(HTTPException):
                backend._obtener_rango_reporte(
                    "rango", "2026-12-08", "2026-12-07"
                )
            with self.assertRaises(HTTPException):
                backend._obtener_rango_reporte("rango", None, None)

    def test_sso_acepta_exactamente_sesenta_segundos_y_el_cruce_de_medianoche(self):
        for backend in (serverSQL, serverSQL2012):
            backend.validar_hora_institucional(40, segundos_actuales=100)
            backend.validar_hora_institucional(86350, segundos_actuales=10)
            with self.assertRaises(HTTPException) as contexto:
                backend.validar_hora_institucional(
                    39, segundos_actuales=100
                )
            self.assertEqual(contexto.exception.status_code, 401)

    def test_sso_solo_acepta_origenes_de_cidrs_configurados(self):
        origen_confiable = SimpleNamespace(
            client=SimpleNamespace(host="192.0.2.10")
        )
        origen_publico = SimpleNamespace(
            client=SimpleNamespace(host="198.51.100.10")
        )
        for backend in (serverSQL, serverSQL2012):
            with patch.dict(
                os.environ,
                {"REDES_CONFIABLES_SSO": "192.0.2.0/24"},
            ):
                backend.validar_red_institucional(origen_confiable)
                with self.assertRaises(HTTPException) as contexto:
                    backend.validar_red_institucional(origen_publico)
                self.assertEqual(contexto.exception.status_code, 403)
            with patch.dict(os.environ, {"REDES_CONFIABLES_SSO": ""}):
                with self.assertRaises(HTTPException) as contexto:
                    backend.validar_red_institucional(origen_confiable)
                self.assertEqual(contexto.exception.status_code, 503)

    def test_ruta_sso_expone_los_parametros_institucionales_compartidos(self):
        for backend in (serverSQL, serverSQL2012):
            esquema = backend.app.openapi()
            ruta = esquema["paths"]["/api/auth/sso"]["post"]
            self.assertIn("requestBody", ruta)
            modelo = ruta["requestBody"]["content"]["application/json"]["schema"]["$ref"]
            nombre_modelo = modelo.rsplit("/", 1)[-1]
            propiedades = esquema["components"]["schemas"][nombre_modelo][
                "properties"
            ]
            self.assertTrue({"cu", "nu", "hu", "iu"}.issubset(propiedades))

    def test_backends_sql_autonomos_no_importan_otros_backends(self):
        self.assertFalse((RAIZ_PROYECTO / "backend" / "server_sql_core.py").exists())
        for nombre in ("serverSQL.py", "serverSQL2012.py"):
            archivo = RAIZ_PROYECTO / "backend" / nombre
            arbol = ast.parse(archivo.read_text(encoding="utf-8"))
            modulos = set()
            for nodo in ast.walk(arbol):
                if isinstance(nodo, ast.Import):
                    modulos.update(alias.name for alias in nodo.names)
                elif isinstance(nodo, ast.ImportFrom):
                    modulos.add(nodo.module or "")
            self.assertFalse(any("motor" in modulo for modulo in modulos))
            self.assertFalse(any("sql_adapter" in modulo for modulo in modulos))
            self.assertFalse(any(modulo == "backend.server" for modulo in modulos))
            self.assertFalse(any("server_sql_core" in modulo for modulo in modulos))

    def test_puntos_de_entrada_sql_no_importan_el_backend_mongo(self):
        for nombre, controlador in (
            ("serverSQL.py", "ODBC Driver 18 for SQL Server"),
            ("serverSQL2012.py", "ODBC Driver 17 for SQL Server"),
        ):
            contenido = (RAIZ_PROYECTO / "backend" / nombre).read_text(encoding="utf-8")
            self.assertIn(controlador, contenido)
            self.assertNotIn("backend.server import app", contenido)
            self.assertNotIn("server_sql_core", contenido)
            self.assertNotIn("sql_adapter", contenido)

    def test_dependencias_sql_no_instalan_motor_ni_pymongo(self):
        archivo = RAIZ_PROYECTO / "backend" / "requirements-sql.txt"
        requisitos = archivo.read_text(encoding="utf-8").lower()
        self.assertNotIn("motor", requisitos)
        self.assertNotIn("pymongo", requisitos)

    def test_respuesta_paginada_conserva_el_contrato_del_frontend(self):
        esperada = {
            "items": [{"id": "muestra-1"}],
            "total": 21,
            "page": 2,
            "size": 20,
            "pages": 2,
        }
        for backend in (serverSQL, serverSQL2012):
            self.assertEqual(
                backend.crear_respuesta_paginada(
                    [{"id": "muestra-1"}], 21, 2, 20
                ),
                esperada,
            )

    def test_esquema_sql_usa_ids_enteros_autoincrementales(self):
        esquema = (
            RAIZ_PROYECTO / "backend" / "TablasPatologia.sql"
        ).read_text(encoding="utf-8")
        for tabla in (
            "usuarios",
            "tipos_muestras",
            "muestras",
            "tarifas",
            "centros_salud",
            "tipos_flora",
            "diagnosticos",
            "bethesda",
        ):
            with self.subTest(tabla=tabla):
                self.assertRegex(
                    esquema,
                    rf"CREATE TABLE dbo\.{tabla} \(\s*id int IDENTITY\(1,1\)",
                )
        for columna in (
            "tipo_muestra_id",
            "muestra_id",
            "tarifa_id",
            "centro_salud_id",
            "usuario_id",
            "flora_microbiana_id",
        ):
            with self.subTest(columna=columna):
                self.assertRegex(esquema, rf"\b{columna} int NOT NULL")
        self.assertNotIn("id nvarchar(36)", esquema)
        self.assertIn("Use una base nueva", esquema)

    def test_backend_sql_devuelve_ids_como_cadenas(self):
        for backend in (serverSQL, serverSQL2012):
            registro = backend._normalizar_identificadores(
                {"id": 7, "muestra_id": 12, "nombre": "Muestra"}
            )
            self.assertEqual(
                registro,
                {"id": "7", "muestra_id": "12", "nombre": "Muestra"},
            )

    def test_insert_sql_obtiene_id_generado_sin_enviarlo(self):
        for backend in (serverSQL, serverSQL2012):
            consulta, parametros = backend._crear_insert(
                "tipos_muestras", {"nombre": "Biopsia"}, devolver_id=True
            )
            self.assertIn("OUTPUT INSERTED.id", consulta)
            self.assertNotIn("[id]", consulta)
            self.assertEqual(parametros, ("Biopsia",))

    def test_cada_backend_usa_su_cadena_de_conexion_independiente(self):
        from unittest.mock import patch

        with patch.dict(
            os.environ,
            {
                "SQLSERVER_CONNECTION_STRING": "",
                "SQLSERVER_HOST": "sql-pruebas.invalid",
                "SQLSERVER_DATABASE": "PatologiaDB",
                "SQLSERVER_USER": "usuario-prueba",
                "SQLSERVER_PASSWORD": "clave-prueba",
                "SQLSERVER_TRUSTED_AUTH": "false",
            },
        ):
            cadena_2025 = serverSQL._cadena_conexion()
            cadena_2012 = serverSQL2012._cadena_conexion()
            self.assertIn("ODBC Driver 18 for SQL Server", cadena_2025)
            self.assertIn("Encrypt=yes", cadena_2025)
            self.assertIn("ODBC Driver 17 for SQL Server", cadena_2012)
            self.assertIn("Encrypt=no", cadena_2012)
            self.assertIn("PatologiaDB", cadena_2025)
            self.assertIn("PatologiaDB", cadena_2012)


if __name__ == "__main__":
    unittest.main()
