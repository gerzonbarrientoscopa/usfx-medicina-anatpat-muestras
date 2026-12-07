import React from "react";
import { BrowserRouter } from "react-router-dom";
import { AuthProvider } from "@/contexts/AuthContext";
import { AppRoutes } from "@/routes/AppRoutes";
import { Toaster } from "sonner";
import "./App.css";

function App() {
  const rutaBaseConfigurada = process.env.REACT_APP_BASE_PATH || "/";
  const rutaBase = `/${rutaBaseConfigurada}`.replace(/\/+/g, "/").replace(/\/$/, "") || "/";

  return (
    <AuthProvider>
      <BrowserRouter basename={rutaBase === "/" ? undefined : rutaBase}>
        <AppRoutes />
        <Toaster position="top-right" richColors />
      </BrowserRouter>
    </AuthProvider>
  );
}
export default App;
