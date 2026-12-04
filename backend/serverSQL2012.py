"""Punto de entrada independiente para SQL Server 2012."""

import os

os.environ["PATOLOGIA_SQL_VERSION"] = "2012"

from backend.server_sql_core import app  # noqa: E402
