# 📘 Guía Completa de Instalación - Sistema de Patología Médica

## 📋 Tabla de Contenidos

1. [Requisitos Previos](#requisitos-previos)
2. [Arquitectura del Sistema](#arquitectura-del-sistema)
3. [Opción A: Instalación Monolítica (Simple)](#opción-a-instalación-monolítica-simple)
4. [Opción B: Instalación con Microservicios (Recomendada)](#opción-b-instalación-con-microservicios-recomendada)
5. [Configuración de Visual Studio Code](#configuración-de-visual-studio-code)
6. [Docker y Docker Compose](#docker-y-docker-compose)
7. [Troubleshooting](#troubleshooting)
8. [Deployment en Producción](#deployment-en-producción)

---

## 📋 Requisitos Previos

### Software Necesario:

1. **Visual Studio Code** (última versión)
   - Descargar: https://code.visualstudio.com/

2. **Node.js v18+** y **Yarn**
   ```bash
   # Verificar instalación
   node --version  # Debe mostrar v18.x o superior
   npm --version
   
   # Instalar Yarn
   npm install -g yarn
   ```

3. **Python 3.11+**
   ```bash
   # Verificar instalación
   python --version  # Debe mostrar 3.11.x o superior
   ```

4. **Docker Desktop** (para contenedores)
   - Descargar: https://www.docker.com/products/docker-desktop/

5. **MongoDB** (local o Docker)
   - Opción 1: https://www.mongodb.com/try/download/community
   - Opción 2: Usar Docker (recomendado)

### Extensiones Recomendadas para VS Code:

- **Python** (Microsoft)
- **Pylance** (Microsoft)
- **ES7+ React/Redux/React-Native snippets**
- **Tailwind CSS IntelliSense**
- **Docker** (Microsoft)
- **Thunder Client** (para probar APIs)

---

## 🏗️ Arquitectura del Sistema

### Arquitectura Monolítica (Tradicional)

```
┌─────────────────────────────────────────────────┐
│                   Frontend                       │
│              React + Tailwind CSS                │
│                 Puerto: 3000                     │
└──────────────────┬──────────────────────────────┘
                   │
                   ↓
┌─────────────────────────────────────────────────┐
│                Backend Monolito                  │
│              FastAPI + Python                    │
│                 Puerto: 8001                     │
│  ┌───────────────────────────────────────────┐  │
│  │  • Auth + Usuarios                        │  │
│  │  • CRUDs Administrativos                  │  │
│  │  • Recepción de Estudios                  │  │
│  │  • Resultados Médicos                     │  │
│  └───────────────────────────────────────────┘  │
└──────────────────┬──────────────────────────────┘
                   │
                   ↓
┌─────────────────────────────────────────────────┐
│                   MongoDB                        │
│           Base de Datos Única                    │
│                 Puerto: 27017                    │
└─────────────────────────────────────────────────┘
```

### Arquitectura de Microservicios (Moderna) ⭐ RECOMENDADA

```
┌─────────────────────────────────────────────────┐
│                   Frontend                       │
│              React + Tailwind CSS                │
│                 Puerto: 3000                     │
└──────────────────┬──────────────────────────────┘
                   │
                   ↓
┌─────────────────────────────────────────────────┐
│              API Gateway (Nginx)                 │
│           Enrutamiento Inteligente               │
│                 Puerto: 80/443                   │
└─┬────────┬────────┬────────┬──────────────────┬─┘
  │        │        │        │                  │
  ↓        ↓        ↓        ↓                  ↓
┌──────┐ ┌──────┐ ┌───────┐ ┌────────┐ ┌────────────┐
│ Auth │ │Admin │ │Reception│ │Medical│ │   Shared   │
│Service│ │Service│ │Service│ │Service│ │  Libraries │
│:8001 │ │:8002 │ │:8003  │ │:8004  │ └────────────┘
└──┬───┘ └──┬───┘ └───┬───┘ └───┬───┘
   │        │         │         │
   ↓        ↓         ↓         ↓
┌───────┐ ┌───────┐ ┌────────┐ ┌─────────┐
│auth_db│ │admin_db│ │recep_db│ │medical_db│
└───────┘ └───────┘ └────────┘ └─────────┘
     MongoDB (Puerto: 27017)
```

**Ventajas de Microservicios:**
- ✅ Escalabilidad independiente
- ✅ Desarrollo y deployment independiente
- ✅ Mejor organización del código
- ✅ Aislamiento de fallos
- ✅ Bases de datos independientes
- ✅ Código reutilizable (shared)

---

## 🚀 Opción A: Instalación Monolítica (Simple)

Esta opción usa un solo servidor backend (como está actualmente en producción).

### Paso 1: Crear Estructura del Proyecto

```bash
mkdir sistema-patologia
cd sistema-patologia
mkdir backend frontend
```

### Paso 2: Configurar Backend

#### 2.1 Crear entorno virtual

```bash
cd backend
python -m venv venv

# Activar entorno virtual:
# Windows PowerShell:
venv\Scripts\Activate.ps1
# Windows CMD:
venv\Scripts\activate.bat
# Mac/Linux:
source venv/bin/activate
```

#### 2.2 Crear requirements.txt

```txt
fastapi==0.110.1
uvicorn==0.25.0
python-dotenv>=1.0.1
pymongo==4.5.0
pydantic>=2.6.4
email-validator>=2.2.0
pyjwt>=2.10.1
bcrypt==4.1.3
passlib>=1.7.4
motor==3.3.1
python-jose>=3.3.0
python-multipart>=0.0.9
```

#### 2.3 Instalar dependencias

```bash
pip install -r requirements.txt
```

#### 2.4 Crear archivo .env

```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=patologia_db
CORS_ORIGINS=http://localhost:3000
JWT_SECRET_KEY=tu-secret-key-super-seguro-cambialo-en-produccion
```

#### 2.5 Copiar server.py

Copiar el archivo `backend/server.py` que está en `/app/backend/server.py`

#### 2.6 Ejecutar Backend

```bash
uvicorn server:app --reload --host 0.0.0.0 --port 8001
```

### Paso 3: Configurar Frontend

```bash
cd ../frontend

# Inicializar proyecto React (si no existe)
npx create-react-app .

# Instalar dependencias
yarn add axios react-router-dom
yarn add @radix-ui/react-dialog @radix-ui/react-select @radix-ui/react-label 
yarn add @radix-ui/react-checkbox @radix-ui/react-tabs
yarn add class-variance-authority clsx tailwind-merge
yarn add lucide-react sonner date-fns
yarn add -D tailwindcss postcss autoprefixer @craco/craco tailwindcss-animate

# Configurar Tailwind
npx tailwindcss init -p
```

#### 3.1 Crear craco.config.js

```javascript
module.exports = {
  style: {
    postcss: {
      plugins: [
        require('tailwindcss'),
        require('autoprefixer'),
      ],
    },
  },
};
```

#### 3.2 Actualizar package.json (scripts)

```json
"scripts": {
  "start": "craco start",
  "build": "craco build",
  "test": "craco test"
}
```

#### 3.3 Crear .env

```env
REACT_APP_BACKEND_URL=http://localhost:8001
```

#### 3.4 Copiar código fuente

Copiar toda la estructura de `/app/frontend/src/` a tu proyecto.

#### 3.5 Ejecutar Frontend

```bash
yarn start
```

### Paso 4: Iniciar MongoDB

```bash
# Opción Docker (recomendada)
docker run -d -p 27017:27017 --name mongodb mongo:7.0

# O instalar localmente desde mongodb.com
```

### ✅ Verificar Instalación Monolítica

- Frontend: http://localhost:3000
- Backend: http://localhost:8001
- API Docs: http://localhost:8001/docs
- Login: admin@patologia.com / admin123

---

## 🏗️ Opción B: Instalación con Microservicios (Recomendada)

### Ventajas:
- Código más organizado y mantenible
- Validación de datos con Pydantic
- Respuestas tipadas (SuccessResponse, ErrorResponse)
- Códigos autoincrementales automáticos
- Excepciones personalizadas
- Inyección de dependencias
- Bases de datos independientes

### Estructura de Carpetas

```
sistema-patologia/
├── microservices/
│   ├── shared/                    # Código compartido
│   │   ├── __init__.py
│   │   ├── database.py           # Gestión MongoDB
│   │   ├── responses.py          # Respuestas tipadas
│   │   ├── exceptions.py         # Excepciones personalizadas
│   │   ├── security.py           # JWT, bcrypt
│   │   └── validators.py         # Validadores Pydantic
│   │
│   ├── auth-service/             # Microservicio de Auth
│   │   ├── server.py
│   │   ├── models.py
│   │   ├── requirements.txt
│   │   └── .env
│   │
│   ├── admin-service/            # Microservicio Admin
│   │   ├── server.py
│   │   ├── models.py
│   │   ├── requirements.txt
│   │   └── .env
│   │
│   ├── reception-service/        # Microservicio Recepción
│   │   ├── server.py
│   │   ├── models.py
│   │   ├── requirements.txt
│   │   └── .env
│   │
│   └── medical-service/          # Microservicio Médico
│       ├── server.py
│       ├── models.py
│       ├── requirements.txt
│       └── .env
│
├── frontend/                      # React App
└── docker-compose.yml            # Orquestación
```

### Paso 1: Crear Estructura

```bash
mkdir -p sistema-patologia/microservices/{shared,auth-service,admin-service,reception-service,medical-service}
cd sistema-patologia
```

### Paso 2: Copiar Código Compartido (Shared)

Crear archivos en `microservices/shared/`:

#### shared/__init__.py
```python
# Archivo vacío para hacer el directorio un paquete Python
```

#### shared/database.py
```python
from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional
import os

class Database:
    client: Optional[AsyncIOMotorClient] = None
    
    @classmethod
    async def connect_to_database(cls, db_url: str, db_name: str):
        """Conectar a MongoDB"""
        cls.client = AsyncIOMotorClient(db_url)
        return cls.client[db_name]
    
    @classmethod
    async def close_database_connection(cls):
        """Cerrar conexión a MongoDB"""
        if cls.client:
            cls.client.close()

async def get_database(db_name: str):
    """Dependency para obtener la base de datos"""
    mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    db = await Database.connect_to_database(mongo_url, db_name)
    try:
        yield db
    finally:
        pass
```

#### shared/responses.py
```python
from typing import TypeVar, Generic, Optional
from pydantic import BaseModel

T = TypeVar('T')

class SuccessResponse(BaseModel, Generic[T]):
    """Respuesta exitosa estándar"""
    success: bool = True
    message: str
    data: Optional[T] = None

class ErrorResponse(BaseModel):
    """Respuesta de error estándar"""
    success: bool = False
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None
```

#### shared/exceptions.py
```python
from fastapi import HTTPException, status

class ServiceException(HTTPException):
    """Excepción base del servicio"""
    def __init__(self, message: str, status_code: int = status.HTTP_400_BAD_REQUEST, code: str = None):
        super().__init__(status_code=status_code, detail=message)
        self.code = code or "SERVICE_ERROR"

class ValidationException(ServiceException):
    """Error de validación"""
    def __init__(self, message: str, field: str = None):
        super().__init__(
            message=f"Error de validación{f' en {field}' if field else ''}: {message}",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="VALIDATION_ERROR"
        )

class NotFoundException(ServiceException):
    """Recurso no encontrado"""
    def __init__(self, resource: str, identifier: str = None):
        message = f"{resource} no encontrado"
        if identifier:
            message += f": {identifier}"
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND"
        )

class ConflictException(ServiceException):
    """Conflicto (ej: ya existe)"""
    def __init__(self, resource: str, field: str = None):
        message = f"{resource} ya existe"
        if field:
            message += f" con {field}"
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            code="CONFLICT"
        )

class UnauthorizedException(ServiceException):
    """No autorizado"""
    def __init__(self, message: str = "No autorizado"):
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED"
        )
```

#### shared/security.py
```python
from datetime import datetime, timezone, timedelta
from typing import Optional
import os
from jose import jwt, JWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import bcrypt

SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

security = HTTPBearer()

def hash_password(password: str) -> str:
    """Encriptar contraseña con bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verificar contraseña"""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Crear token JWT"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str) -> dict:
    """Verificar y decodificar token JWT"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado"
        )

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Dependency: Obtener usuario actual del token"""
    token = credentials.credentials
    payload = verify_token(token)
    return payload
```

#### shared/validators.py
```python
import re

def validate_codigo(v: str, pattern: str = r'^[A-Z0-9]{3,20}$') -> str:
    """Validar formato de código"""
    if not re.match(pattern, v):
        raise ValueError(f'Código debe ser alfanumérico mayúsculas de 3-20 caracteres')
    return v

def validate_ci(v: str) -> str:
    """Validar CI boliviano"""
    if not v or len(v) < 5:
        raise ValueError('CI debe tener al menos 5 caracteres')
    return v

def validate_nombre(v: str, min_length: int = 2) -> str:
    """Validar nombre"""
    if not v or len(v.strip()) < min_length:
        raise ValueError(f'Nombre debe tener al menos {min_length} caracteres')
    return v.strip()

def validate_telefono(v: str) -> str:
    """Validar teléfono"""
    if v and not re.match(r'^[0-9+\-\s()]{7,20}$', v):
        raise ValueError('Formato de teléfono inválido')
    return v

def validate_precio(v: float) -> float:
    """Validar precio"""
    if v < 0:
        raise ValueError('El precio no puede ser negativo')
    return round(v, 2)
```

### Paso 3: Configurar Microservicio AUTH-SERVICE

#### auth-service/requirements.txt
```txt
fastapi==0.110.1
uvicorn==0.25.0
python-dotenv>=1.0.1
motor==3.3.1
pydantic>=2.6.4
email-validator>=2.2.0
python-jose>=3.3.0
bcrypt==4.1.3
```

#### auth-service/.env
```env
MONGO_URL=mongodb://localhost:27017
CORS_ORIGINS=http://localhost:3000
JWT_SECRET_KEY=tu-secret-key-super-seguro-cambialo-en-produccion
```

#### Copiar server.py y models.py

Copiar los archivos de `/app/microservices/auth-service/`

#### Instalar y ejecutar

```bash
cd microservices/auth-service
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python server.py
```

**Puerto:** 8001
**Base de datos:** auth_db

### Paso 4: Configurar Microservicio ADMIN-SERVICE

#### admin-service/requirements.txt
```txt
fastapi==0.110.1
uvicorn==0.25.0
python-dotenv>=1.0.1
motor==3.3.1
pydantic>=2.6.4
email-validator>=2.2.0
python-jose>=3.3.0
```

#### admin-service/.env
```env
MONGO_URL=mongodb://localhost:27017
CORS_ORIGINS=http://localhost:3000
JWT_SECRET_KEY=tu-secret-key-super-seguro-cambialo-en-produccion
```

#### Copiar server.py y models.py

Copiar los archivos de `/app/microservices/admin-service/`

**IMPORTANTE:** Combinar el contenido de `endpoints_extra.py` en `server.py`

#### Instalar y ejecutar

```bash
cd microservices/admin-service
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python server.py
```

**Puerto:** 8002
**Base de datos:** admin_db

### Paso 5: Configurar Frontend

El frontend permanece igual que en la instalación monolítica, pero debe estar configurado para llamar a los microservicios correspondientes.

```bash
cd frontend
yarn install
yarn start
```

---

## 🐳 Docker y Docker Compose

### Dockerfile para cada Microservicio

#### Dockerfile.auth
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY microservices/shared /app/shared
COPY microservices/auth-service /app
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE 8001
CMD ["python", "server.py"]
```

#### Dockerfile.admin
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY microservices/shared /app/shared
COPY microservices/admin-service /app
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE 8002
CMD ["python", "server.py"]
```

### docker-compose.yml para Microservicios

```yaml
version: '3.8'

services:
  # MongoDB
  mongodb:
    image: mongo:7.0
    container_name: patologia-mongodb
    restart: unless-stopped
    ports:
      - "27017:27017"
    volumes:
      - mongodb_data:/data/db
    networks:
      - patologia-network

  # Auth Service
  auth-service:
    build:
      context: .
      dockerfile: Dockerfile.auth
    container_name: auth-service
    restart: unless-stopped
    ports:
      - "8001:8001"
    environment:
      - MONGO_URL=mongodb://mongodb:27017
      - CORS_ORIGINS=http://localhost:3000
      - JWT_SECRET_KEY=tu-secret-key-super-seguro
    depends_on:
      - mongodb
    networks:
      - patologia-network

  # Admin Service
  admin-service:
    build:
      context: .
      dockerfile: Dockerfile.admin
    container_name: admin-service
    restart: unless-stopped
    ports:
      - "8002:8002"
    environment:
      - MONGO_URL=mongodb://mongodb:27017
      - CORS_ORIGINS=http://localhost:3000
      - JWT_SECRET_KEY=tu-secret-key-super-seguro
    depends_on:
      - mongodb
    networks:
      - patologia-network

  # Frontend
  frontend:
    build:
      context: .
      dockerfile: Dockerfile.frontend
    container_name: patologia-frontend
    restart: unless-stopped
    ports:
      - "3000:3000"
    environment:
      - REACT_APP_BACKEND_URL=http://localhost:8001
    depends_on:
      - auth-service
      - admin-service
    networks:
      - patologia-network

volumes:
  mongodb_data:

networks:
  patologia-network:
    driver: bridge
```

### Comandos Docker Compose

```bash
# Iniciar todos los servicios
docker-compose up -d

# Ver logs
docker-compose logs -f

# Ver logs de un servicio específico
docker-compose logs -f auth-service

# Reiniciar un servicio
docker-compose restart auth-service

# Reconstruir después de cambios
docker-compose up -d --build

# Detener todo
docker-compose down

# Detener y eliminar volúmenes
docker-compose down -v
```

---

## 🔧 Configuración de Visual Studio Code

### 1. Estructura de Workspace

Crear archivo `.vscode/settings.json`:

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/microservices/auth-service/venv/bin/python",
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": true,
  "python.formatting.provider": "black",
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.organizeImports": true
  },
  "[python]": {
    "editor.defaultFormatter": "ms-python.python"
  },
  "[javascript]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  },
  "[javascriptreact]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  }
}
```

### 2. Múltiples Terminales

Configurar terminales para cada servicio:

```json
// .vscode/tasks.json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "Auth Service",
      "type": "shell",
      "command": "cd microservices/auth-service && source venv/bin/activate && python server.py",
      "problemMatcher": [],
      "presentation": {
        "group": "microservices"
      }
    },
    {
      "label": "Admin Service",
      "type": "shell",
      "command": "cd microservices/admin-service && source venv/bin/activate && python server.py",
      "problemMatcher": [],
      "presentation": {
        "group": "microservices"
      }
    },
    {
      "label": "Frontend",
      "type": "shell",
      "command": "cd frontend && yarn start",
      "problemMatcher": [],
      "presentation": {
        "group": "frontend"
      }
    }
  ]
}
```

### 3. Debugging

Configurar `.vscode/launch.json`:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Auth Service",
      "type": "python",
      "request": "launch",
      "program": "${workspaceFolder}/microservices/auth-service/server.py",
      "console": "integratedTerminal",
      "cwd": "${workspaceFolder}/microservices/auth-service"
    },
    {
      "name": "Admin Service",
      "type": "python",
      "request": "launch",
      "program": "${workspaceFolder}/microservices/admin-service/server.py",
      "console": "integratedTerminal",
      "cwd": "${workspaceFolder}/microservices/admin-service"
    }
  ]
}
```

---

## 🔍 Testing de Microservicios

### Usando Thunder Client en VS Code

1. Instalar extensión **Thunder Client**
2. Crear colección "Patología Microservicios"

#### Requests de ejemplo:

**1. Login (Auth Service)**
```http
POST http://localhost:8001/api/auth/login
Content-Type: application/json

{
  "correo": "admin@patologia.com",
  "password": "admin123"
}
```

**2. Crear Tipo de Muestra (Admin Service)**
```http
POST http://localhost:8002/api/tipos-muestras
Authorization: Bearer {token}
Content-Type: application/json

{
  "codigo": "AUTO",
  "numero": 1,
  "nombre": "Biopsia de Piel"
}
```

**Respuesta:**
```json
{
  "success": true,
  "message": "Tipo de muestra creado exitosamente",
  "data": {
    "codigo": "TM0001",
    "numero": 1,
    "nombre": "Biopsia de Piel",
    "created_at": "2025-01-16T12:00:00Z"
  }
}
```

### Usando cURL

```bash
# Login
TOKEN=$(curl -s -X POST http://localhost:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"correo":"admin@patologia.com","password":"admin123"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")

# Crear tipo de muestra
curl -X POST http://localhost:8002/api/tipos-muestras \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"codigo":"AUTO","numero":1,"nombre":"Biopsia de Piel"}'
```

---

## 📊 Códigos Autoincrementales

### Cómo funcionan:

Todos los CRUDs generan códigos automáticamente:

```python
# Enviar "AUTO" o dejar vacío
{
  "codigo": "AUTO",  # o ""
  "nombre": "Mi entidad"
}

# El backend genera automáticamente:
# TM0001, TM0002, TM0003... (Tipos de Muestras)
# MUE001, MUE002, MUE003... (Muestras)
# TAR001, TAR002, TAR003... (Tarifas)
# CS0001, CS0002, CS0003... (Centros de Salud)
# USR0001, USR0002, USR0003... (Usuarios)
# etc.
```

### Prefijos por Entidad:

| Entidad | Prefijo | Ejemplo |
|---------|---------|---------|
| Usuario | USR | USR0001 |
| Tipo Muestra | TM | TM0001 |
| Muestra | MUE | MUE001 |
| Tarifa | TAR | TAR001 |
| Centro Salud | CS | CS0001 |
| Tipo Flora | TF | TF0001 |
| Diagnóstico | DG | DG0001 |
| Bethesda | BE | BE0001 |

---

## 🆘 Troubleshooting

### Problema: Puerto ya en uso

```bash
# Windows
netstat -ano | findstr :8001
taskkill /PID <número_PID> /F

# Mac/Linux
lsof -ti:8001 | xargs kill -9
```

### Problema: ModuleNotFoundError: No module named 'shared'

```bash
# Asegurarse de que la carpeta shared está en el path
export PYTHONPATH="${PYTHONPATH}:/ruta/a/microservices"

# O agregar al inicio de server.py:
import sys
sys.path.append('/ruta/completa/a/microservices')
```

### Problema: MongoDB no conecta

```bash
# Verificar que MongoDB está corriendo
docker ps | grep mongo

# Iniciar MongoDB
docker start mongodb

# Ver logs
docker logs mongodb
```

### Problema: Error al importar módulos compartidos

Asegurarse de tener `__init__.py` en la carpeta shared:

```bash
touch microservices/shared/__init__.py
```

### Problema: CORS error en frontend

Verificar que el .env de cada microservicio tiene:
```env
CORS_ORIGINS=http://localhost:3000,http://localhost:3001
```

---

## 🚀 Deployment en Producción

### 1. Variables de Entorno

**CRÍTICO: Cambiar en producción:**

```env
# Generar secret key seguro:
JWT_SECRET_KEY=$(openssl rand -hex 32)

# MongoDB Atlas (cloud)
MONGO_URL=mongodb+srv://user:pass@cluster.mongodb.net/

# CORS específico
CORS_ORIGINS=https://midominio.com,https://www.midominio.com
```

### 2. Docker en Producción

```bash
# Build optimizado
docker-compose -f docker-compose.prod.yml build --no-cache

# Deploy
docker-compose -f docker-compose.prod.yml up -d

# Healthcheck
docker-compose ps
docker-compose logs --tail=100
```

### 3. Nginx como API Gateway

```nginx
upstream auth_service {
    server auth-service:8001;
}

upstream admin_service {
    server admin-service:8002;
}

server {
    listen 80;
    server_name api.midominio.com;

    location /api/auth {
        proxy_pass http://auth_service;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /api/usuarios {
        proxy_pass http://auth_service;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /api/ {
        proxy_pass http://admin_service;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 4. Monitoreo

```bash
# Logs en tiempo real
docker-compose logs -f --tail=100

# Recursos
docker stats

# Salud de servicios
curl http://localhost:8001/health
curl http://localhost:8002/health
```

---

## 📚 Recursos Adicionales

### Documentación de APIs

Cada microservicio tiene su documentación automática:

- Auth Service: http://localhost:8001/docs
- Admin Service: http://localhost:8002/docs
- Reception Service: http://localhost:8003/docs (cuando esté implementado)
- Medical Service: http://localhost:8004/docs (cuando esté implementado)

### Bases de Datos

Cada microservicio tiene su propia base de datos:

```javascript
// Conectar con MongoDB Compass o mongosh:
mongodb://localhost:27017/auth_db
mongodb://localhost:27017/admin_db
mongodb://localhost:27017/reception_db
mongodb://localhost:27017/medical_db
```

---

## 🎯 Resumen de Puertos

| Servicio | Puerto | Base de Datos |
|----------|--------|---------------|
| Frontend | 3000 | - |
| Auth Service | 8001 | auth_db |
| Admin Service | 8002 | admin_db |
| Reception Service | 8003 | reception_db |
| Medical Service | 8004 | medical_db |
| MongoDB | 27017 | Todas las DB |
| Nginx (Gateway) | 80/443 | - |

---

## ✅ Checklist de Instalación

### Monolítico:
- [ ] Python 3.11+ instalado
- [ ] Node.js 18+ y Yarn instalados
- [ ] MongoDB corriendo (local o Docker)
- [ ] Backend ejecutándose en :8001
- [ ] Frontend ejecutándose en :3000
- [ ] Login funcionando con admin@patologia.com

### Microservicios:
- [ ] Carpeta shared con todos los archivos
- [ ] Auth Service ejecutándose en :8001
- [ ] Admin Service ejecutándose en :8002
- [ ] MongoDB con múltiples bases de datos
- [ ] Frontend conectándose a microservicios
- [ ] Códigos autoincrementales funcionando
- [ ] Respuestas tipadas (SuccessResponse)
- [ ] Validación de datos con Pydantic

---

**¡Felicidades! 🎉 Tu sistema está listo para desarrollo o producción.**
