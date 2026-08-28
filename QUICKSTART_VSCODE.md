# 🎯 Quick Start - Visual Studio Code

Esta es una guía rápida visual para configurar el proyecto en VS Code paso a paso.

## 📦 Paso 1: Preparar tu computadora

### Instalar herramientas necesarias:

1. **Visual Studio Code**: https://code.visualstudio.com/
2. **Node.js v18+**: https://nodejs.org/
3. **Python 3.11+**: https://www.python.org/downloads/
4. **Docker Desktop**: https://www.docker.com/products/docker-desktop/

## 🚀 Paso 2: Crear el proyecto

### Opción A: Descargar desde Emergent
Si tienes acceso al código generado en Emergent, descarga todo el proyecto.

### Opción B: Crear manualmente
```bash
# Crear carpeta del proyecto
mkdir sistema-patologia
cd sistema-patologia

# Crear estructura
mkdir backend frontend
```

## 📝 Paso 3: Configurar Backend en VS Code

### 3.1 Abrir VS Code
```bash
code .
```

### 3.2 Abrir Terminal integrada
- Presiona: `Ctrl + ñ` (Windows/Linux) o `Cmd + ñ` (Mac)
- O Menu: Terminal → New Terminal

### 3.3 Crear entorno virtual Python
```bash
# En la terminal de VS Code:
cd backend
python -m venv venv

# Activar:
# Windows PowerShell:
venv\Scripts\Activate.ps1
# Windows CMD:
venv\Scripts\activate.bat
# Mac/Linux:
source venv/bin/activate
```

**✅ Verás** `(venv)` al inicio de tu línea de comando.

### 3.4 Crear archivos necesarios

**Crear `backend/requirements.txt`:**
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

**Crear `backend/.env`:**
```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=patologia_db
CORS_ORIGINS=http://localhost:3000
JWT_SECRET_KEY=tu-secret-key-super-seguro-cambialo-en-produccion
```

**Crear `backend/server.py`:**
- Copia TODO el código del archivo `server.py` que te proporcioné
- Es un archivo grande (~1000 líneas)

### 3.5 Instalar dependencias
```bash
# Asegúrate de estar en la carpeta backend con venv activado
pip install -r requirements.txt
```

**⏱️ Esto tomará 1-2 minutos**

## 🎨 Paso 4: Configurar Frontend en VS Code

### 4.1 Abrir nueva terminal
- Click en `+` en la terminal de VS Code
- O presiona: `Ctrl + Shift + ñ`

### 4.2 Navegar a frontend
```bash
cd frontend
```

### 4.3 Inicializar proyecto React
```bash
# Si no tienes create-react-app:
npx create-react-app .

# O si la carpeta ya tiene archivos:
npx create-react-app . --template cra-template
```

### 4.4 Instalar dependencias adicionales
```bash
# Usar yarn (recomendado) o npm
yarn add axios react-router-dom
yarn add @radix-ui/react-dialog @radix-ui/react-select @radix-ui/react-label 
yarn add @radix-ui/react-checkbox @radix-ui/react-tabs
yarn add class-variance-authority clsx tailwind-merge
yarn add lucide-react sonner date-fns
yarn add -D tailwindcss postcss autoprefixer @craco/craco tailwindcss-animate
```

**⏱️ Esto tomará 2-3 minutos**

### 4.5 Configurar Tailwind
```bash
npx tailwindcss init -p
```

### 4.6 Crear archivos de configuración

**Crear `frontend/craco.config.js`:**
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

**Crear `frontend/.env`:**
```env
REACT_APP_BACKEND_URL=http://localhost:8001
```

**Actualizar `frontend/package.json` (sección scripts):**
```json
"scripts": {
  "start": "craco start",
  "build": "craco build",
  "test": "craco test"
}
```

### 4.7 Copiar archivos del código

Estructura que debes crear en `frontend/src/`:

```
src/
├── components/
│   ├── ui/
│   │   ├── button.jsx
│   │   ├── input.jsx
│   │   ├── label.jsx
│   │   ├── dialog.jsx
│   │   ├── select.jsx
│   │   ├── card.jsx
│   │   ├── textarea.jsx
│   │   ├── checkbox.jsx
│   │   ├── tabs.jsx
│   │   ├── table.jsx
│   │   └── sonner.jsx
│   ├── DashboardLayout.js
│   ├── DataTable.js
│   └── DashboardCard.js
├── contexts/
│   └── AuthContext.js
├── lib/
│   ├── api.js
│   └── utils.js
├── pages/
│   ├── LoginPage.js
│   ├── admin/
│   │   ├── DashboardPage.js
│   │   ├── UsuariosPage.js
│   │   ├── TiposMuestrasPage.js
│   │   ├── CentrosSaludPage.js
│   │   ├── PacientesPage.js
│   │   ├── TiposFloraPage.js
│   │   ├── DiagnosticosPage.js
│   │   └── BethesdaPage.js
│   ├── recepcionista/
│   │   └── RecepcionPage.js
│   └── medico/
│       └── ResultadosPage.js
├── App.js
├── App.css
├── index.css
└── index.js
```

**💡 Tip:** Usa el explorador de archivos de VS Code (panel izquierdo) para crear las carpetas y archivos.

## 🗄️ Paso 5: Instalar MongoDB

### Opción Rápida: Docker
```bash
# En una nueva terminal:
docker run -d -p 27017:27017 --name mongodb mongo:7.0
```

### Opción Completa: Instalación local
1. Descargar de: https://www.mongodb.com/try/download/community
2. Instalar siguiendo el wizard
3. Iniciar el servicio

## ▶️ Paso 6: Ejecutar la aplicación

### Terminal 1 - Backend
```bash
cd backend
# Activar venv si no está activo
source venv/bin/activate  # Windows: venv\Scripts\activate
uvicorn server:app --reload --host 0.0.0.0 --port 8001
```

**✅ Deberías ver:**
```
INFO:     Uvicorn running on http://0.0.0.0:8001
INFO:     Application startup complete.
```

### Terminal 2 - Frontend
```bash
cd frontend
yarn start
```

**✅ Deberías ver:**
```
Compiled successfully!
You can now view frontend in the browser.
Local: http://localhost:3000
```

### 🎉 Acceder
1. Abre tu navegador en: http://localhost:3000
2. Login: `admin@patologia.com` / `admin123`

## 🐳 Paso 7: (Opcional) Usar Docker

### 7.1 Crear Dockerfiles
Ya están creados en la raíz del proyecto:
- `Dockerfile.backend`
- `Dockerfile.frontend`
- `docker-compose.yml`

### 7.2 Ejecutar con Docker
```bash
# Desde la raíz del proyecto
docker-compose up -d

# Ver logs
docker-compose logs -f
```

## 🔧 Extensiones Recomendadas de VS Code

Instala estas extensiones para mejor experiencia:

1. **Python** (Microsoft) - IntelliSense para Python
2. **Pylance** (Microsoft) - Análisis de código Python
3. **ES7+ React/Redux/React-Native snippets** - Snippets de React
4. **Tailwind CSS IntelliSense** - Autocompletado de Tailwind
5. **Docker** (Microsoft) - Gestión de contenedores
6. **GitLens** - Mejor experiencia con Git
7. **Thunder Client** - Cliente REST API dentro de VS Code

### Cómo instalar extensiones:
1. Click en el ícono de extensiones (cuadrado con 4 cuadros pequeños)
2. Buscar el nombre de la extensión
3. Click en "Install"

## 📊 Verificar que todo funciona

### Checklist:
- [ ] Backend responde en http://localhost:8001/api
- [ ] Frontend carga en http://localhost:3000
- [ ] MongoDB está corriendo (puerto 27017)
- [ ] Puedes hacer login con las credenciales demo
- [ ] No hay errores en la consola del navegador (F12)
- [ ] No hay errores en las terminales de VS Code

## 🆘 Problemas Comunes

### Error: "Puerto 8001 ya en uso"
```bash
# Windows
netstat -ano | findstr :8001
taskkill /PID <número_PID> /F

# Mac/Linux
lsof -ti:8001 | xargs kill -9
```

### Error: "Module not found"
```bash
# Backend:
pip install -r requirements.txt

# Frontend:
yarn install
```

### Error: "Cannot connect to MongoDB"
```bash
# Verificar que MongoDB está corriendo:
docker ps | grep mongo

# O iniciar MongoDB:
docker start mongodb
```

## 🎯 Siguiente Paso

Una vez que todo funcione:
1. ✅ Explora el código en VS Code
2. ✅ Lee `GUIA_INSTALACION.md` para más detalles
3. ✅ Comienza a personalizar según tus necesidades

---

**¡Felicidades! 🎉 Tu entorno de desarrollo está listo.**
