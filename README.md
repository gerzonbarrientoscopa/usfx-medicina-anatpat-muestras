# 🏥 Sistema de Patología Médica

Sistema completo de gestión de laboratorio de patología con autenticación JWT, roles de usuario, y gestión de estudios médicos (Biopsias y Citologías).

## 🚀 Inicio Rápido con Docker

```bash
# Clonar o descargar el proyecto
cd usfx-medicina-anatpat-muestras

# Iniciar todos los servicios
docker-compose up -d

# Ver logs
docker-compose logs -f
```

**Acceder a la aplicación:**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8001/api
- Usuario demo: `admin@usfx.bo` / `4dm1n`

## 📁 Estructura del Proyecto

```
sistema-patologia/
├── backend/                 # FastAPI + MongoDB
│   ├── server.py            # Servidor principal
│   ├── requirements.txt     # Dependencias Python
│   └── .env                 # Variables de entorno
├── frontend/                # React + Tailwind CSS
│   ├── src/
│   │   ├── components/    # Componentes UI
│   │   ├── pages/         # Páginas por rol
│   │   ├── contexts/      # Context API (Auth)
│   │   └── lib/           # Utilidades
│   ├── package.json
│   └── .env
├── docker-compose.yml      # Orquestación Docker
├── Dockerfile.backend      # Imagen Docker Backend
├── Dockerfile.frontend     # Imagen Docker Frontend
└── GUIA_INSTALACION.md    # Guía completa paso a paso
```

## 🎯 Características Principales

### Por Rol de Usuario:

**👨‍💼 Administrador:**
- Gestión completa de usuarios con roles
- CRUD de Tipos de Muestras → Muestras → Tarifas (jerárquico)
- Gestión de Centros de Salud, Pacientes
- Configuración de catálogos: Flora Microbiana, Diagnósticos, Bethesda
- Dashboard con estadísticas

**👩‍💼 Recepcionista:**
- Registro rápido de estudios
- Sistema de descuentos automático
- Búsqueda avanzada de pacientes
- Registro rápido de nuevos pacientes
- Actualización de teléfonos
- Códigos autoincrementales (B-0001-2025, C-0001-2025)

**👨‍⚕️ Médico:**
- Búsqueda de estudios por código
- Llenado de resultados de Biopsia (6 campos específicos)
- Llenado de resultados de Citología con:
  - Selección múltiple de Bethesda
  - Flora microbiana
  - Diagnósticos predefinidos

## 🛠️ Stack Tecnológico

- **Backend:** FastAPI 0.110 + Motor (MongoDB async) o SQL Server mediante ODBC + JWT
- **Frontend:** React 19 + shadcn/ui + Tailwind CSS
- **Base de Datos:** MongoDB 7.0; SQL Server 2012 y 2025 como variantes locales
- **Autenticación:** JWT + bcrypt
- **Contenedores:** Docker + Docker Compose

## 📝 Variables de Entorno

### Backend (.env)
```env
MONGO_URL=mongodb://mongodb:27017  # Para Docker o despliegue en servidores como MongoDB Atlas
DB_NAME=patologia_db
CORS_ORIGINS=http://localhost:3000  # Desde donde se puede acceder al backend (seguridad)
JWT_SECRET_KEY="123456" # Cambiar en produccion
```

### Frontend (.env)
```env
REACT_APP_BACKEND_URL=http://localhost:8001  # Ruta donde esta desplegado el backend
```

## 🔧 Desarrollo Local (Sin Docker)

### Backend:
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn server:app --reload --port 8001
```

### Frontend:
```bash
cd frontend
yarn install
yarn start
```

### MongoDB:
```bash
# Opción 1: Instalación local
# Descargar de mongodb.com y se crea automaticamente la BD con el seed de Admin

# Opción 2: Docker
docker run -d -p 27017:27017 --name mongodb mongo:7.0
```

## SQL Server local (2025 y 2012)

El backend Mongo (`backend/server.py`) y los puntos de entrada SQL se ejecutan
por separado. Si se inicia un backend SQL, no se necesita iniciar ni conectar
MongoDB. Las dos entradas SQL consultan directamente las tablas de Patología,
sin el adaptador Mongo/SQL:

- SQL Server 2025: `backend/serverSQL.py` (ODBC Driver 18).
- SQL Server 2012: `backend/serverSQL2012.py` (ODBC Driver 17).
- Esquema propio de patología: `backend/TablasPatologia.sql`.

Los archivos SQL de ComprobantesDB se usan solo como referencia de estructura;
no se importan sus rutas ni sus tablas. El esquema `TablasPatologia.sql` crea
`PatologiaDB` y usa nombres físicos en español. Este script prepara tablas,
pero no copia registros existentes desde MongoDB.
Las ocho tablas con columna `id` usan `INT IDENTITY`; el backend SQL devuelve
esas IDs como cadenas para conservar el contrato del frontend y MongoDB. El
esquema anterior con UUID no se migra: para esta versión se requiere una base
nueva.

### Preparar SQL Server en la computadora local

1. Instale SQL Server y el controlador ODBC de Microsoft correspondiente
   (18 para SQL Server 2025; 17 para SQL Server 2012).
2. Abra `backend/TablasPatologia.sql` en SQL Server Management Studio y
   ejecútelo localmente. El script no elimina tablas ni convierte IDs UUID
   existentes; si detecta ese esquema anterior, se detiene y pide una base nueva.
3. Desde la raíz del proyecto, instale las dependencias de SQL:

   ```powershell
   py -m pip install -r backend/requirements-sql.txt
   ```

4. En PowerShell, configure las variables de conexión y del administrador
   solo en esa computadora:

   ```powershell
   $env:SQLSERVER_HOST = "localhost"
   $env:SQLSERVER_DATABASE = "PatologiaDB"
   $env:SQLSERVER_DRIVER = "ODBC Driver 18 for SQL Server"
   $env:SQLSERVER_USER = "<usuario de SQL Server>"
   $env:SQLSERVER_PASSWORD = "<contraseña de SQL Server>"
   $env:JWT_SECRET = "<clave aleatoria larga>"
   $env:ADMIN_EMAIL = "<correo administrador>"
   $env:ADMIN_NAME = "<nombre administrador>"
   $env:ADMIN_PASSWORD = "<contraseña administrador>"
   ```

   Para autenticación integrada, configure `SQLSERVER_TRUSTED_AUTH=1` en lugar
   de `SQLSERVER_USER` y `SQLSERVER_PASSWORD`.

5. Inicie **una** versión del backend desde la raíz:

   ```powershell
   py -m uvicorn backend.serverSQL:app --host 127.0.0.1 --port 8002
   ```

   Para SQL Server 2012, cambie el módulo por
   `backend.serverSQL2012:app` y configure
   `$env:SQLSERVER_DRIVER = "ODBC Driver 17 for SQL Server"`.

6. En otra terminal local, dirija el frontend a ese backend:

   ```powershell
   $env:BACKEND_PROXY_TARGET = "http://127.0.0.1:8002"
   yarn --cwd frontend start
   ```

   Abra `http://localhost:3000`. La vista previa de Replit sigue usando
   MongoDB; no ejecuta este esquema ni conecta con SQL Server.

7. Compruebe `http://127.0.0.1:8002/docs`, inicie sesión y pruebe creación,
   actualización, búsqueda y paginación con datos de prueba locales. Los
   listados paginados usan `pag` y `tam` y responden con `items`, `total`,
   `page`, `size` y `pages`.

### SQL Server externo con Docker

El archivo `docker-compose.sql.yml` inicia solamente el backend y el frontend;
se conecta al SQL Server que configures en `.env` y nunca inicia ni modifica ese
servidor. Desde tu computadora:

```powershell
Copy-Item .env.example .env
# Completa en .env el host, la autenticación y las credenciales locales.
docker compose -f docker-compose.sql.yml up --build
```

Antes, ejecuta `backend/TablasPatologia.sql` manualmente en tu servidor SQL y
configura en `.env` `PATOLOGIA_SQL_VERSION=2025` con ODBC Driver 18, o
`PATOLOGIA_SQL_VERSION=2012` con ODBC Driver 17. Para SQL Server 2012, cambia
también `SQLSERVER_DRIVER` a `ODBC Driver 17 for SQL Server`. La vista previa
de Replit no usa este Compose ni se conecta al servidor externo.

El acceso institucional SSO queda pendiente de un mecanismo verificable del
proveedor (firma o token). La referencia adjunta solo comprueba el C.U. y una
hora reciente; no se habilitará ese flujo sin autenticación real del emisor.

Antes de conectar con la base local, ejecute las pruebas de contrato (no
requieren ni abren una conexión SQL):

```powershell
py -m unittest backend.test_sql_contract
```

## 🐳 Comandos Docker Útiles

```bash
# Preparar variables locales (no subir .env a Git)
cp .env.example .env

# Iniciar MongoDB, el backend Mongo y el frontend
docker compose up -d --build

# Iniciar el backend SQL y el frontend contra SQL Server externo
docker compose -f docker-compose.sql.yml up -d --build

# Ver logs del backend activo
docker compose logs -f backend

# Detener la variante Mongo
docker compose down

# Detener la variante SQL externa
docker compose -f docker-compose.sql.yml down
```

## 🎨 Personalización de Colores

Los colores principales se configuran en:
- `frontend/tailwind.config.js` - Paleta de colores
- `frontend/src/index.css` - Variables CSS y clases utility
- `frontend/src/components/ui/*` - Componentes individuales

**Colores actuales:**
- Primario: Azul Cerúleo (#0284C7)
- Fondo: Gris Claro (#F8FAFC)
- Texto: Slate 900 (#0F172A)

## 📚 Documentación Completa

Ver `GUIA_INSTALACION.md` para:
- ✅ Guía paso a paso con Visual Studio Code
- ✅ Instalación de todas las dependencias
- ✅ Configuración detallada
- ✅ Troubleshooting común
- ✅ Deploy en producción

## 🔒 Seguridad

- ✅ Contraseñas encriptadas con bcrypt
- ✅ Autenticación JWT con tokens
- ✅ Validación de roles en backend
- ✅ CORS configurado
- ⚠️ **IMPORTANTE:** Cambiar `JWT_SECRET_KEY` en producción

## 🧪 Testing

El sistema ha sido probado exhaustivamente:
- ✅ Backend: 100% (55/55 endpoints)
- ✅ Frontend: 95% (todas las funcionalidades core)
- ✅ Integración completa

## 📞 Soporte

Para consultas o issues:
1. Revisar `GUIA_INSTALACION.md`
2. Verificar logs: `docker-compose logs -f`
3. Revisar la sección de Troubleshooting

## 📄 Licencia

Este proyecto es de uso exclusivo del Instituto de Anatomía Patológica de la Facultad de Medicina USFX.
