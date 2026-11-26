#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# Comprobar la configuración sin mostrar valores sensibles.
for variable in MONGO_URL DB_NAME JWT_SECRET ADMIN_EMAIL ADMIN_NAME ADMIN_PASSWORD; do
  if [[ -z "${!variable:-}" ]]; then
    echo "Falta configurar la variable ${variable} en Replit." >&2
    exit 1
  fi
done

procesos=()
limpiar() {
  trap - EXIT INT TERM
  for proceso in "${procesos[@]}"; do
    kill -- "-${proceso}" 2>/dev/null || true
  done
  wait || true
}
trap limpiar EXIT INT TERM

# Separar los grupos permite detener también los procesos secundarios de React.
setsid python -m uvicorn backend.server:app --host 127.0.0.1 --port 8000 &
procesos+=("$!")
setsid env HOST=0.0.0.0 PORT=5000 BROWSER=none REACT_APP_BACKEND_URL= \
  yarn --cwd frontend start &
procesos+=("$!")

# Si alguno termina, detener ambos y comunicar el fallo al flujo.
set +e
wait -n "${procesos[@]}"
resultado=$?
set -e
if [[ "$resultado" -eq 0 ]]; then
  resultado=1
fi
exit "$resultado"
