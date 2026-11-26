# Sistema de Patología Médica en Replit

## Estructura y tecnologías
- Mantener el proyecto importado: React 19 con CRACO en `frontend/`, FastAPI y Motor en `backend/`, MongoDB externo.
- No migrar la base de datos ni sustituir la autenticación JWT como parte de la configuración de ejecución.
- Los mensajes de commits y los comentarios nuevos deben estar en español y usar el usuario Git configurado.

## Ejecución
- Pulsar **Run** para ejecutar el flujo **Sistema de patología**.
- Comando equivalente: `bash scripts/start-replit.sh`.
- React escucha en `0.0.0.0:5000`; redirige `/api` a FastAPI en `127.0.0.1:8000`.
- La aplicación usa rutas relativas para funcionar dentro de la vista previa. El lanzador deja `REACT_APP_BACKEND_URL` vacío de forma intencionada.
- Si falla un servicio, el lanzador detiene ambos para no dejar procesos huérfanos.

## Configuración
- Secrets necesarios: `MONGO_URL`, `JWT_SECRET`, `ADMIN_EMAIL`, `ADMIN_NAME`, `ADMIN_PASSWORD`. No guardar valores en archivos ni imprimirlos.
- `DB_NAME=patologia_db` está configurado para desarrollo.
- El backend crea el administrador inicial si no existe. **El comportamiento heredado también sincroniza su contraseña con `ADMIN_PASSWORD` al arrancar**; no apuntar a una base de producción sin considerar este efecto.
- Si MongoDB Atlas rechaza la conexión, revisar credenciales, permisos del usuario y reglas de acceso de red en Atlas.
- No usar Docker ni entornos virtuales manuales.

## Dependencias y comprobaciones
- Python se administra con `pyproject.toml` y `uv.lock`; `backend/requirements.txt` conserva las dependencias originales.
- Frontend: `yarn --cwd frontend install --frozen-lockfile`.
- Compilación de frontend: `yarn --cwd frontend build`.
- Sintaxis del backend: `python -m py_compile backend/server.py`.
- Las pruebas de acceso deben evitar imprimir contraseñas, tokens o información clínica.
