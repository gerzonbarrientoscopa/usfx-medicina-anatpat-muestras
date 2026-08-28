import { Routes, Route, Navigate } from "react-router-dom";

import { ProtectedRoute } from "@/components/ProtectedRoute";

import { DashboardLayout } from "@/components/DashboardLayout";

import { useAuth } from "@/contexts/AuthContext";

import { LoginPage } from '@/pages/LoginPage';
import { DashboardPage } from '@/pages/admin/DashboardPage';
import { UsuariosPage } from '@/pages/admin/UsuariosPage';
import { TiposMuestrasPage } from '@/pages/admin/TiposMuestrasPage';
import { CentrosSaludPage } from '@/pages/admin/CentrosSaludPage';
import { PacientesPage } from '@/pages/admin/PacientesPage';
import { TiposFloraPage } from '@/pages/admin/TiposFloraPage';
import { DiagnosticosPage } from '@/pages/admin/DiagnosticosPage';
import { BethesdaPage } from '@/pages/admin/BethesdaPage';
import { RecepcionPage } from '@/pages/recepcionista/RecepcionPage';
import { ResultadosPage } from '@/pages/medico/ResultadosPage';
import { ReporteSeguros } from '@/pages/estadistica/ReporteSeguros';
 

export function AppRoutes() {
  const { user } = useAuth();

  return (
    <Routes>
      <Route
        path="/login"
        element={user ? <Navigate to="/" /> : <LoginPage />}
      />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route
          index
          element={
            <Navigate
              to={
                user?.rol === "Administrador"
                  ? "/dashboard"
                  : user?.rol === "Recepcionista"
                    ? "/recepcion"
                    : user?.rol === "Estadistica"
                      ? "/estadistica"
                      : "/resultados"
              }
            />
          }
        />
        {/* Admin Routes */}
        <Route
          path="dashboard"
          element={
            <ProtectedRoute roles={["Administrador"]}>
              <DashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="usuarios"
          element={
            <ProtectedRoute roles={["Administrador"]}>
              <UsuariosPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="tipos-muestras"
          element={
            <ProtectedRoute roles={["Administrador"]}>
              <TiposMuestrasPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="centros-salud"
          element={
            <ProtectedRoute roles={["Administrador"]}>
              <CentrosSaludPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="pacientes"
          element={
            <ProtectedRoute roles={["Administrador", "Recepcionista"]}>
              <PacientesPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="tipos-flora"
          element={
            <ProtectedRoute roles={["Administrador"]}>
              <TiposFloraPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="diagnosticos"
          element={
            <ProtectedRoute roles={["Administrador"]}>
              <DiagnosticosPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="bethesda"
          element={
            <ProtectedRoute roles={["Administrador"]}>
              <BethesdaPage />
            </ProtectedRoute>
          }
        />

        {/* Recepcionista Routes */}
        <Route
          path="recepcion"
          element={
            <ProtectedRoute roles={["Recepcionista", "Administrador"]}>
              <RecepcionPage />
            </ProtectedRoute>
          }
        />

        {/* Medico Routes */}
        <Route
          path="resultados"
          element={
            <ProtectedRoute roles={["Medico", "Administrador"]}>
              <ResultadosPage />
            </ProtectedRoute>
          }
        />

        {/* Estadistica Routes */}
        <Route
          path="estadistica"
          element={
            <ProtectedRoute roles={["Estadistica", "Administrador"]}>
              <ReporteSeguros />
            </ProtectedRoute>
          }
        />
      </Route>
      <Route path="*" element={<Navigate to="/" />} />
    </Routes>
  );
}
