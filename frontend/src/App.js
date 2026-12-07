import React from "react";
import { BrowserRouter } from "react-router-dom";
import { AuthProvider, useAuth } from "@/contexts/AuthContext";
import { AppRoutes } from "@/routes/AppRoutes";
import { Toaster } from "sonner";
import PaginaErrorAccesoInstitucional from "@/pages/PaginaErrorAccesoInstitucional";
import "./App.css";

function ContenidoAplicacion() {
  const { errorAccesoInstitucional } = useAuth();
  if (errorAccesoInstitucional) {
    return (
      <PaginaErrorAccesoInstitucional
        error={errorAccesoInstitucional}
      />
    );
  }
  return <AppRoutes />;
}

function App() {
  const rutaBaseConfigurada = process.env.REACT_APP_BASE_PATH || "";
  const rutaBase = `/${rutaBaseConfigurada}`
    .replace(/\/+/g, "/")
    .replace(/\/$/, "");

  return (
    <AuthProvider>
      <BrowserRouter basename={rutaBase || undefined}>
        <ContenidoAplicacion />
        <Toaster position="top-right" richColors />
      </BrowserRouter>
    </AuthProvider>
  );
}
export default App;
