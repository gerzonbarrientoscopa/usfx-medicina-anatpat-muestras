"""Punto de entrada independiente para SQL Server 2025."""

import os

os.environ["PATOLOGIA_SQL_VERSION"] = "2025"

from backend.server_sql_core import app  # noqa: E402
