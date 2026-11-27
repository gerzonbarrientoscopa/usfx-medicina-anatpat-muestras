"""Punto de entrada local para SQL Server 2025."""

import os

os.environ["PATOLOGIA_BACKEND"] = "sqlserver"
os.environ["PATOLOGIA_SQL_VERSION"] = "2025"

from backend.server import app  # noqa: E402
