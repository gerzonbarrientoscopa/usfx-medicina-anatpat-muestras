import ast
import os
import unittest
from pathlib import Path

os.environ.setdefault("JWT_SECRET", "valor-de-prueba-no-secreto")
os.environ.setdefault("ADMIN_EMAIL", "admin@example.invalid")
os.environ.setdefault("ADMIN_PASSWORD", "valor-de-prueba-no-secreto")
os.environ.setdefault("ADMIN_NAME", "Administrador de prueba")

from backend import server_sql_core
from backend.server_sql_core import app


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
        rutas_sql = {
            (metodo, ruta.path)
            for ruta in app.routes
            if ruta.path.startswith("/api/")
            for metodo in ruta.methods or set()
            if metodo in VERBOS_API
        }
        self.assertEqual(rutas_sql, obtener_rutas_mongo())

    def test_endpoints_catalogo_exponen_esquema_de_solicitud(self):
        esquema = app.openapi()
        self.assertIn(
            "requestBody",
            esquema["paths"]["/api/muestras"]["post"],
        )
        self.assertIn(
            "requestBody",
            esquema["paths"]["/api/tarifas/{tarifa_id}"]["put"],
        )

    def test_backend_sql_no_importa_motor_ni_adaptador(self):
        archivo = RAIZ_PROYECTO / "backend" / "server_sql_core.py"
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

    def test_puntos_de_entrada_sql_no_importan_el_backend_mongo(self):
        for nombre in ("serverSQL.py", "serverSQL2012.py"):
            contenido = (
                RAIZ_PROYECTO / "backend" / nombre
            ).read_text(encoding="utf-8")
            self.assertIn("backend.server_sql_core import app", contenido)
            self.assertNotIn("backend.server import app", contenido)
            self.assertNotIn("sql_adapter", contenido)

    def test_dependencias_sql_no_instalan_motor_ni_pymongo(self):
        archivo = RAIZ_PROYECTO / "backend" / "requirements-sql.txt"
        requisitos = archivo.read_text(encoding="utf-8").lower()
        self.assertNotIn("motor", requisitos)
        self.assertNotIn("pymongo", requisitos)

    def test_respuesta_paginada_conserva_el_contrato_del_frontend(self):
        respuesta = server_sql_core.crear_respuesta_paginada(
            [{"id": "muestra-1"}], 21, 2, 20
        )
        self.assertEqual(
            respuesta,
            {
                "items": [{"id": "muestra-1"}],
                "total": 21,
                "page": 2,
                "size": 20,
                "pages": 2,
            },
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
        registro = server_sql_core._normalizar_identificadores(
            {"id": 7, "muestra_id": 12, "nombre": "Muestra"}
        )
        self.assertEqual(
            registro,
            {"id": "7", "muestra_id": "12", "nombre": "Muestra"},
        )

    def test_insert_sql_obtiene_id_generado_sin_enviarlo(self):
        consulta, parametros = server_sql_core._crear_insert(
            "tipos_muestras", {"nombre": "Biopsia"}, devolver_id=True
        )
        self.assertIn("OUTPUT INSERTED.id", consulta)
        self.assertNotIn("[id]", consulta)
        self.assertEqual(parametros, ("Biopsia",))

    def test_cada_entrada_usa_el_controlador_que_corresponde(self):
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
                "SQLSERVER_DRIVER": "",
            },
        ):
            with patch.object(server_sql_core, "VERSION_SQL", "2025"):
                self.assertIn(
                    "ODBC Driver 18 for SQL Server",
                    server_sql_core._cadena_conexion(),
                )
            with patch.object(server_sql_core, "VERSION_SQL", "2012"):
                self.assertIn(
                    "ODBC Driver 17 for SQL Server",
                    server_sql_core._cadena_conexion(),
                )


if __name__ == "__main__":
    unittest.main()
