# 📖 Ejemplos Prácticos - Microservicios

## 🎯 Índice

1. [Ejemplos de Uso de APIs](#ejemplos-de-uso-de-apis)
2. [Códigos Autoincrementales en Acción](#códigos-autoincrementales-en-acción)
3. [Manejo de Errores](#manejo-de-errores)
4. [Validación de Datos](#validación-de-datos)
5. [Inyección de Dependencias](#inyección-de-dependencias)
6. [Consumo desde Frontend](#consumo-desde-frontend)

---

## 🚀 Ejemplos de Uso de APIs

### 1. Autenticación (Auth Service - Puerto 8001)

#### Login
```bash
curl -X POST http://localhost:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "correo": "admin@patologia.com",
    "password": "admin123"
  }'
```

**Respuesta exitosa:**
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "usuario": {
    "codigo": "ADMIN001",
    "nombre": "Administrador",
    "correo": "admin@patologia.com",
    "rol": "Administrador",
    "created_at": "2025-01-16T10:00:00Z",
    "is_active": true
  },
  "expires_in": 86400
}
```

#### Obtener usuario actual
```bash
curl -X GET http://localhost:8001/api/auth/me \
  -H "Authorization: Bearer {token}"
```

### 2. Crear Usuario con Código Autoincremental

```bash
curl -X POST http://localhost:8001/api/usuarios \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "AUTO",
    "nombre": "Dr. Juan Pérez",
    "correo": "juan.perez@hospital.com",
    "password": "segura123",
    "rol": "Medico"
  }'
```

**Respuesta:**
```json
{
  "success": true,
  "message": "Usuario creado exitosamente",
  "data": {
    "codigo": "USR0002",
    "nombre": "Dr. Juan Pérez",
    "correo": "juan.perez@hospital.com",
    "rol": "Medico",
    "created_at": "2025-01-16T12:30:00Z",
    "is_active": true
  }
}
```

### 3. CRUDs Administrativos (Admin Service - Puerto 8002)

#### Crear Tipo de Muestra
```bash
curl -X POST http://localhost:8002/api/tipos-muestras \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "AUTO",
    "numero": 1,
    "nombre": "Biopsia de Piel"
  }'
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
    "created_at": "2025-01-16T13:00:00Z"
  }
}
```

#### Listar Tipos de Muestras
```bash
curl -X GET http://localhost:8002/api/tipos-muestras \
  -H "Authorization: Bearer {token}"
```

#### Crear Muestra con Relación
```bash
curl -X POST http://localhost:8002/api/muestras \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "AUTO",
    "numero": 1,
    "nombre": "Biopsia Incisional",
    "tipo_muestra_codigo": "TM0001",
    "tipo_estudio": "Biopsia"
  }'
```

**Respuesta:**
```json
{
  "success": true,
  "message": "Muestra creada exitosamente",
  "data": {
    "codigo": "MUE001",
    "numero": 1,
    "nombre": "Biopsia Incisional",
    "tipo_muestra_codigo": "TM0001",
    "tipo_estudio": "Biopsia",
    "created_at": "2025-01-16T13:05:00Z"
  }
}
```

#### Crear Tarifa con Descuento
```bash
curl -X POST http://localhost:8002/api/tarifas \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "AUTO",
    "nombre": "Tarifa Estándar Biopsia",
    "precio": 150.00,
    "nombre_descuento": "Descuento Tercera Edad",
    "monto_descuento": 30.00,
    "muestra_codigo": "MUE001",
    "vigente": true
  }'
```

**Respuesta:**
```json
{
  "success": true,
  "message": "Tarifa creada exitosamente",
  "data": {
    "codigo": "TAR001",
    "nombre": "Tarifa Estándar Biopsia",
    "precio": 150.0,
    "nombre_descuento": "Descuento Tercera Edad",
    "monto_descuento": 30.0,
    "muestra_codigo": "MUE001",
    "vigente": true,
    "created_at": "2025-01-16T13:10:00Z"
  }
}
```

#### Listar Tarifas con Filtros
```bash
# Solo tarifas vigentes
curl -X GET "http://localhost:8002/api/tarifas?vigente=true" \
  -H "Authorization: Bearer {token}"

# Tarifas de una muestra específica
curl -X GET "http://localhost:8002/api/tarifas?muestra_codigo=MUE001" \
  -H "Authorization: Bearer {token}"

# Combinar filtros
curl -X GET "http://localhost:8002/api/tarifas?muestra_codigo=MUE001&vigente=true" \
  -H "Authorization: Bearer {token}"
```

#### Crear Centro de Salud
```bash
curl -X POST http://localhost:8002/api/centros-salud \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "AUTO",
    "nombre": "Hospital General",
    "direccion": "Av. Principal 123",
    "telefono": "2-2345678",
    "email": "contacto@hospitalgeneral.bo"
  }'
```

#### Crear Paciente
```bash
curl -X POST http://localhost:8002/api/pacientes \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "ci": "12345678",
    "apellido_paterno": "González",
    "apellido_materno": "Morales",
    "nombres": "María Elena",
    "sexo": "Femenino",
    "fecha_nacimiento": "1980-05-15",
    "direccion": "Calle Los Pinos 456",
    "telefono": "7654321"
  }'
```

#### Buscar Pacientes
```bash
# Buscar por CI
curl -X GET "http://localhost:8002/api/pacientes?search=12345" \
  -H "Authorization: Bearer {token}"

# Buscar por nombre
curl -X GET "http://localhost:8002/api/pacientes?search=María" \
  -H "Authorization: Bearer {token}"

# Buscar por apellido
curl -X GET "http://localhost:8002/api/pacientes?search=González" \
  -H "Authorization: Bearer {token}"
```

#### Actualizar Solo Teléfono de Paciente
```bash
curl -X PATCH http://localhost:8002/api/pacientes/12345678/telefono \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "telefono": "7777777"
  }'
```

---

## 🔢 Códigos Autoincrementales en Acción

### Ejemplo Completo: Flujo de Creación

```bash
# 1. Login
TOKEN=$(curl -s -X POST http://localhost:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"correo":"admin@patologia.com","password":"admin123"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")

# 2. Crear 3 tipos de muestras con códigos AUTO
for i in 1 2 3; do
  curl -X POST http://localhost:8002/api/tipos-muestras \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"codigo\":\"AUTO\",\"numero\":$i,\"nombre\":\"Tipo $i\"}"
  echo ""
done

# Resultado: TM0001, TM0002, TM0003

# 3. Crear 5 usuarios automáticos
for i in {1..5}; do
  curl -X POST http://localhost:8001/api/usuarios \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "{
      \"codigo\":\"AUTO\",
      \"nombre\":\"Usuario $i\",
      \"correo\":\"user$i@test.com\",
      \"password\":\"pass123\",
      \"rol\":\"Medico\"
    }"
  echo ""
done

# Resultado: USR0001, USR0002, USR0003, USR0004, USR0005
```

### Verificar Secuencia Autoincremental

```bash
# Listar todos los usuarios
curl -X GET http://localhost:8001/api/usuarios \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -m json.tool

# Output mostrará:
# ADMIN001 (creado al inicio)
# USR0001, USR0002, USR0003... (autogenerados)
```

---

## ❌ Manejo de Errores

### 1. Error de Validación (422)

**Request con datos inválidos:**
```bash
curl -X POST http://localhost:8002/api/tipos-muestras \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "AUTO",
    "numero": -1,
    "nombre": "X"
  }'
```

**Respuesta:**
```json
{
  "success": false,
  "error": "Error de validación: numero debe ser mayor o igual a 1",
  "detail": "validation_error",
  "code": "VALIDATION_ERROR"
}
```

### 2. Recurso No Encontrado (404)

```bash
curl -X GET http://localhost:8002/api/tipos-muestras/NOEXISTE \
  -H "Authorization: Bearer {token}"
```

**Respuesta:**
```json
{
  "success": false,
  "error": "Tipo de muestra no encontrado: NOEXISTE",
  "code": "NOT_FOUND"
}
```

### 3. Conflicto - Ya Existe (409)

```bash
# Intentar crear usuario con correo duplicado
curl -X POST http://localhost:8001/api/usuarios \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "AUTO",
    "nombre": "Test",
    "correo": "admin@patologia.com",
    "password": "test123",
    "rol": "Medico"
  }'
```

**Respuesta:**
```json
{
  "success": false,
  "error": "Usuario ya existe con correo",
  "code": "CONFLICT"
}
```

### 4. No Autorizado (401)

```bash
# Sin token
curl -X GET http://localhost:8002/api/tipos-muestras
```

**Respuesta:**
```json
{
  "detail": "Not authenticated"
}
```

```bash
# Token inválido
curl -X GET http://localhost:8002/api/tipos-muestras \
  -H "Authorization: Bearer token_invalido"
```

**Respuesta:**
```json
{
  "success": false,
  "error": "Token inválido o expirado",
  "code": "UNAUTHORIZED"
}
```

### 5. Acceso Denegado (403)

```bash
# Usuario Medico intentando crear usuario (solo Admin)
curl -X POST http://localhost:8001/api/usuarios \
  -H "Authorization: Bearer {token_de_medico}" \
  -H "Content-Type: application/json" \
  -d '{...}'
```

**Respuesta:**
```json
{
  "success": false,
  "error": "Requiere rol Administrador",
  "code": "UNAUTHORIZED"
}
```

---

## ✅ Validación de Datos

### Validadores en Acción

#### 1. Validación de Código
```python
# El validador acepta solo códigos alfanuméricos mayúsculas
# Válido: "USR001", "TM0001", "ABC123"
# Inválido: "usr001" (minúsculas), "USR 001" (espacios), "USR-001" (guiones)
```

**Ejemplo de error:**
```bash
curl -X POST http://localhost:8002/api/tipos-muestras \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "tm-001",
    "numero": 1,
    "nombre": "Test"
  }'
```

**Respuesta:**
```json
{
  "detail": [
    {
      "loc": ["body", "codigo"],
      "msg": "Código debe ser alfanumérico mayúsculas de 3-20 caracteres",
      "type": "value_error"
    }
  ]
}
```

#### 2. Validación de Email
```bash
curl -X POST http://localhost:8001/api/usuarios \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "AUTO",
    "nombre": "Test",
    "correo": "email_invalido",
    "password": "test123",
    "rol": "Medico"
  }'
```

**Respuesta:**
```json
{
  "detail": [
    {
      "loc": ["body", "correo"],
      "msg": "value is not a valid email address",
      "type": "value_error.email"
    }
  ]
}
```

#### 3. Validación de Precio
```bash
curl -X POST http://localhost:8002/api/tarifas \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "AUTO",
    "nombre": "Tarifa Test",
    "precio": -50.00,
    "muestra_codigo": "MUE001"
  }'
```

**Respuesta:**
```json
{
  "detail": [
    {
      "loc": ["body", "precio"],
      "msg": "El precio no puede ser negativo",
      "type": "value_error"
    }
  ]
}
```

---

## 🔧 Inyección de Dependencias

### Ejemplos en el Código del Backend

#### 1. Dependency para obtener DB
```python
# En cualquier endpoint
@app.get("/api/tipos-muestras")
async def list_tipos_muestras(
    db: AsyncIOMotorDatabase = Depends(get_admin_db),  # ← Inyección
    current_user: dict = Depends(get_current_user)     # ← Inyección
):
    tipos = await db.tipos_muestras.find({}, {"_id": 0}).to_list(1000)
    return SuccessResponse(message="OK", data=tipos)
```

#### 2. Dependency para verificar rol
```python
# Helper reutilizable
async def require_admin(current_user: dict = Depends(get_current_user)):
    if current_user.get("rol") != "Administrador":
        raise UnauthorizedException("Requiere rol Administrador")
    return current_user

# Usar en endpoint
@app.post("/api/usuarios")
async def create_usuario(
    usuario: UsuarioCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)  # ← Solo admins
):
    # ... crear usuario
```

#### 3. Dependency en cadena
```python
# Dependency que usa otra dependency
async def get_admin_db():
    async for db in get_database("admin_db"):  # ← Usa get_database
        yield db

# get_database internamente usa:
async def get_database(db_name: str):
    mongo_url = os.environ.get('MONGO_URL')  # ← Config
    db = await Database.connect_to_database(mongo_url, db_name)
    try:
        yield db
    finally:
        pass
```

---

## 💻 Consumo desde Frontend

### Actualizar API Client

```javascript
// frontend/src/lib/api.js
import axios from 'axios';

// Para microservicios, necesitamos múltiples instancias
const authAPI = axios.create({
  baseURL: `${process.env.REACT_APP_AUTH_SERVICE_URL || 'http://localhost:8001'}/api`,
});

const adminAPI = axios.create({
  baseURL: `${process.env.REACT_APP_ADMIN_SERVICE_URL || 'http://localhost:8002'}/api`,
});

// Interceptor para agregar token
[authAPI, adminAPI].forEach(api => {
  api.interceptors.request.use((config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  });

  // Interceptor para manejar respuestas
  api.interceptors.response.use(
    (response) => response,
    (error) => {
      if (error.response?.status === 401) {
        localStorage.removeItem('token');
        window.location.href = '/login';
      }
      return Promise.reject(error);
    }
  );
});

export { authAPI, adminAPI };
```

### Usar en Componentes

```javascript
// frontend/src/pages/admin/TiposMuestrasPage.js
import { adminAPI } from '@/lib/api';

export const TiposMuestrasPage = () => {
  const [tipos, setTipos] = useState([]);

  const fetchTipos = async () => {
    try {
      const response = await adminAPI.get('/tipos-muestras');
      
      // Con microservicios, la respuesta es:
      // { success: true, message: "...", data: [...] }
      if (response.data.success) {
        setTipos(response.data.data);
      }
    } catch (error) {
      // Error handling
      if (error.response?.data?.error) {
        toast.error(error.response.data.error);
      } else {
        toast.error('Error al cargar tipos de muestras');
      }
    }
  };

  const createTipo = async (formData) => {
    try {
      // Enviar "AUTO" para código autoincremental
      const response = await adminAPI.post('/tipos-muestras', {
        codigo: 'AUTO',
        ...formData
      });
      
      if (response.data.success) {
        toast.success(response.data.message);
        // response.data.data contiene el objeto creado con código generado
        console.log('Código generado:', response.data.data.codigo);
        fetchTipos();
      }
    } catch (error) {
      toast.error(error.response?.data?.error || 'Error al crear');
    }
  };

  // ...
};
```

### Hook Personalizado para API

```javascript
// frontend/src/hooks/useAPI.js
import { useState, useCallback } from 'react';
import { authAPI, adminAPI } from '@/lib/api';
import { toast } from 'sonner';

export const useAPI = (apiInstance = adminAPI) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const request = useCallback(async (method, url, data = null) => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await apiInstance[method](url, data);
      
      if (response.data.success) {
        return { success: true, data: response.data.data, message: response.data.message };
      }
      
      throw new Error(response.data.error || 'Error en la petición');
    } catch (err) {
      const errorMessage = err.response?.data?.error || err.message || 'Error desconocido';
      setError(errorMessage);
      toast.error(errorMessage);
      return { success: false, error: errorMessage };
    } finally {
      setLoading(false);
    }
  }, [apiInstance]);

  return { loading, error, request };
};

// Uso:
const { loading, request } = useAPI(adminAPI);

const handleCreate = async () => {
  const result = await request('post', '/tipos-muestras', {
    codigo: 'AUTO',
    nombre: 'Test',
    numero: 1
  });
  
  if (result.success) {
    console.log('Creado:', result.data);
  }
};
```

---

## 📊 Resumen de Respuestas

### Respuestas Exitosas

```typescript
// TypeScript interfaces
interface SuccessResponse<T> {
  success: true;
  message: string;
  data: T;
}

// Ejemplos:
SuccessResponse<Usuario>           // data es un Usuario
SuccessResponse<Usuario[]>         // data es array de Usuarios
SuccessResponse<null>              // data es null (ej: después de eliminar)
```

### Respuestas de Error

```typescript
interface ErrorResponse {
  success: false;
  error: string;
  detail?: string;
  code: string;
}

// Códigos de error:
// - VALIDATION_ERROR (422)
// - NOT_FOUND (404)
// - CONFLICT (409)
// - UNAUTHORIZED (401)
// - FORBIDDEN (403)
// - SERVICE_ERROR (400)
```

---

## 🎯 Buenas Prácticas

### 1. Siempre usar "AUTO" para códigos
```javascript
// ✅ CORRECTO
const formData = {
  codigo: 'AUTO',  // o simplemente omitir
  nombre: 'Mi entidad'
};

// ❌ INCORRECTO - Gestionar códigos manualmente
const formData = {
  codigo: 'TM0015',  // No hacer esto
  nombre: 'Mi entidad'
};
```

### 2. Manejar respuestas correctamente
```javascript
// ✅ CORRECTO
const response = await adminAPI.get('/tipos-muestras');
if (response.data.success) {
  const items = response.data.data;  // ← Acceder a data.data
  setTipos(items);
}

// ❌ INCORRECTO
const response = await adminAPI.get('/tipos-muestras');
setTipos(response.data);  // ← Error: response.data es un objeto con success, message, data
```

### 3. Capturar errores específicos
```javascript
// ✅ CORRECTO
try {
  await adminAPI.post('/tipos-muestras', data);
} catch (error) {
  if (error.response?.status === 409) {
    toast.error('Ya existe un registro con ese código');
  } else if (error.response?.status === 422) {
    toast.error('Datos de validación incorrectos');
  } else {
    toast.error(error.response?.data?.error || 'Error desconocido');
  }
}
```

---

**¡Listo! 🎉 Ahora tienes ejemplos completos de cómo usar los microservicios.**
