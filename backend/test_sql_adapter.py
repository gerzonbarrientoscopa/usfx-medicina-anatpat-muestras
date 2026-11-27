import unittest
from datetime import date

from backend.sql_adapter import TABLAS, _crear_filtro, _normalizar_valor


class PruebasAdaptadorSQL(unittest.TestCase):
    def test_busqueda_compuesta_usa_parametros(self):
        consulta, parametros = _crear_filtro(
            {
                "$or": [
                    {"ci": {"$regex": "123"}},
                    {"apellido_paterno": {"$regex": "123"}},
                ]
            },
            ("ci", "apellido_paterno"),
        )

        self.assertIn("LOWER([ci]) LIKE LOWER(?)", consulta)
        self.assertIn("LOWER([apellido_paterno]) LIKE LOWER(?)", consulta)
        self.assertEqual(parametros, ["%123%", "%123%"])

    def test_regex_de_codigo_respeta_anclas_y_guiones(self):
        consulta, parametros = _crear_filtro(
            {"codigo": {"$regex": "^B-.*-2025$"}},
            ("codigo",),
        )

        self.assertIn("LIKE LOWER(?)", consulta)
        self.assertEqual(parametros, ["B-%-2025"])

    def test_fecha_se_convierte_antes_de_buscar(self):
        consulta, parametros = _crear_filtro(
            {"fecha_recepcion": {"$regex": "^2026-11"}},
            ("fecha_recepcion",),
        )

        self.assertIn("CONVERT(nvarchar(30), [fecha_recepcion], 23)", consulta)
        self.assertEqual(parametros, ["2026-11%"])

    def test_fecha_sql_se_normaliza_a_iso(self):
        self.assertEqual(_normalizar_valor(date(2026, 11, 27)), "2026-11-27")

    def test_tablas_y_columnas_tienen_nombres_fisicos_espanoles(self):
        self.assertIn("centros_salud", TABLAS)
        self.assertIn("resultados_citologia", TABLAS)
        self.assertIn("flora_microbiana_id", TABLAS["resultados_citologia"])
        self.assertIn("centro_salud_id", TABLAS["estudios"])


if __name__ == "__main__":
    unittest.main()
