"""Punto de entrada local para SQL Server 2012."""

import os

os.environ["PATOLOGIA_BACKEND"] = "sqlserver"
os.environ["PATOLOGIA_SQL_VERSION"] = "2012"

from backend.server import app  # noqa: E402
