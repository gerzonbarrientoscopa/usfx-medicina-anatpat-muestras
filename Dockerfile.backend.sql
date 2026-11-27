# Backend FastAPI con ODBC 17 (SQL Server 2012) u ODBC 18 (SQL Server 2025).
FROM python:3.11-slim-bookworm

ARG VERSION_SQL=2025
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PATOLOGIA_BACKEND=sqlserver \
    PATOLOGIA_SQL_VERSION=${VERSION_SQL}

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        curl \
        gnupg \
        unixodbc \
        unixodbc-dev \
        libgssapi-krb5-2 \
    && mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc \
        | gpg --dearmor -o /etc/apt/keyrings/microsoft.gpg \
    && chmod 644 /etc/apt/keyrings/microsoft.gpg \
    && echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/microsoft.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" \
        > /etc/apt/sources.list.d/microsoft-prod.list \
    && apt-get update \
    && if [ "$VERSION_SQL" = "2012" ]; then paquete_odbc=msodbcsql17; else paquete_odbc=msodbcsql18; fi \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends "$paquete_odbc" \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt backend/requirements-sql.txt ./
RUN python -m pip install --upgrade pip \
    && python -m pip install --no-cache-dir -r requirements-sql.txt

COPY backend/ ./backend/

RUN if [ "$VERSION_SQL" = "2012" ]; then \
        python -c "import pyodbc; assert 'ODBC Driver 17 for SQL Server' in pyodbc.drivers()"; \
    else \
        python -c "import pyodbc; assert 'ODBC Driver 18 for SQL Server' in pyodbc.drivers()"; \
    fi \
    && useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app

USER appuser
EXPOSE 8000

CMD ["sh", "-c", "if [ \"$PATOLOGIA_SQL_VERSION\" = \"2012\" ]; then modulo_aplicacion=backend.serverSQL2012:app; else modulo_aplicacion=backend.serverSQL:app; fi; exec python -m uvicorn \"$modulo_aplicacion\" --host 0.0.0.0 --port 8000"]
