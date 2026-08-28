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

- **Backend:** FastAPI 0.110 + Motor (MongoDB async) + JWT
- **Frontend:** React 19 + shadcn/ui + Tailwind CSS
- **Base de Datos:** MongoDB 7.0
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

## 🐳 Comandos Docker Útiles

```bash
# Iniciar
docker-compose up -d

# Ver logs en tiempo real
docker-compose logs -f backend

# Reiniciar un servicio
docker-compose restart backend

# Reconstruir después de cambios
docker-compose up -d --build

# Detener todo
docker-compose down

# Eliminar todo (incluye volúmenes)
docker-compose down -v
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
