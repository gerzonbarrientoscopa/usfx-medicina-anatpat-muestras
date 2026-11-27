import axios from "axios";

const urlServidor = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const URL_API = urlServidor
  ? urlServidor.endsWith("/api")
    ? urlServidor
    : `${urlServidor}/api`
  : "/api";

export const apiClient = axios.create({
  baseURL: URL_API,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use(  
  (config) => {    
    const token = localStorage.getItem("token");    
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error),
);

apiClient.interceptors.response.use(
  (response) => {
    const datos = response.data;
    if (
      datos &&
      !Array.isArray(datos) &&
      Array.isArray(datos.items) &&
      Number.isInteger(datos.page) &&
      Number.isInteger(datos.size)
    ) {
      const elementos = datos.items;
      const configuracion = response.config;
      const paginacion = {
        total: datos.total,
        page: datos.page,
        size: datos.size,
        pages: datos.pages,
      };
      Object.defineProperties(elementos, {
        paginacion: { value: paginacion, configurable: true },
        cargarPagina: {
          configurable: true,
          value: async (numeroPagina) => {
            const ruta = configuracion.url || "";
            const esAbsoluta = /^https?:\/\//i.test(ruta);
            const direccion = new URL(
              ruta,
              esAbsoluta ? undefined : "http://api.local",
            );
            direccion.searchParams.set("pag", String(numeroPagina));
            direccion.searchParams.set("tam", String(paginacion.size));
            const siguiente = await apiClient.get(
              esAbsoluta
                ? direccion.toString()
                : `${direccion.pathname}${direccion.search}`,
            );
            return siguiente.data;
          },
        },
      });
      response.paginacion = paginacion;
      response.data = elementos;
    }
    return response;
  },
  (error) => {
    const detail = error?.response?.data?.detail;
    let friendlyMessage = error?.message || "Error inesperado";
    if (typeof detail === "string") friendlyMessage = detail;
    else if (Array.isArray(detail)) {
      friendlyMessage = detail
        .map((d) =>
          d && typeof d.msg === "string" ? d.msg : JSON.stringify(d),
        )
        .filter(Boolean)
        .join(" | ");
    }
    error.friendlyMessage = friendlyMessage;
    return Promise.reject(error);
  },
);

export function formatFastApiError(err) {
  const detail = err?.response?.data?.detail;
  // 1. Si no hay respuesta del servidor (Error de red / Servidor apagado)
  if (detail == null) {
    return err?.message || "Error de conexión con el servidor";
  }
  // 2. Si es un error personalizado de HTTPException (String directo)
  if (typeof detail === "string") return detail;
  // 3. Si es un error de validación de FastAPI / Pydantic (Array)
  if (Array.isArray(detail)) {
    return detail
      .map((errObj) => {
        if (!errObj || typeof errObj.msg !== "string")
          return JSON.stringify(errObj);
        // Opcional: Traducir mensajes genéricos de Pydantic
        if (errObj.msg === "Field required") return "Este campo es obligatorio";
        if (errObj.msg.includes("should be a valid"))
          return "El formato de este campo no es válido";
        return errObj.msg;
      })
      .filter(Boolean)
      .join(" | ");
  }
  // 4. Caso de respaldo por si el objeto detail tiene otra estructura
  if (detail && typeof detail.msg === "string") return detail.msg;
  return String(detail);
}

export const formatApiError = formatFastApiError;