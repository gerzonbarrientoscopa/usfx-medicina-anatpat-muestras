import React from "react";
import { useAuth } from "@/contexts/AuthContext";
import { Outlet, Link, useLocation } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
  LayoutDashboard,
  Users,
  Building2,
  ClipboardList,
  FileText,
  Microscope,
  LogOut,
  FlaskConical,
  Receipt,
  UserPlus,
  Activity,
  Stethoscope,
  FileBarChart,
} from "lucide-react";

const NavItem = ({ to, icon: Icon, label, active }) => (
  <Link to={to}>
    <Button
      variant={active ? "default" : "ghost"}
      className={`w-full justify-start ${active ? "bg-primary-600 text-white hover:bg-primary-700" : "text-slate-600 hover:bg-slate-100"}`}
      data-testid={`nav-${to.slice(1)}`}
    >
      <Icon className="mr-2 h-4 w-4" />
      {label}
    </Button>
  </Link>
);

export const DashboardLayout = () => {
  const { user, logout } = useAuth();
  const location = useLocation();  

  const getMenuItems = () => {
    if (user.rol === "Administrador") {
      return [
        { to: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
        { to: "/usuarios", icon: Users, label: "Usuarios" },
        {
          to: "/tipos-muestras",
          icon: FlaskConical,
          label: "Tipos de Muestras",
        },
        { to: "/centros-salud", icon: Building2, label: "Centros de Salud" },
        { to: "/pacientes", icon: UserPlus, label: "Pacientes" },
        { to: "/tipos-flora", icon: Microscope, label: "Flora Microbiana" },
        { to: "/diagnosticos", icon: ClipboardList, label: "Diagnósticos" },
        { to: "/bethesda", icon: FileText, label: "Bethesda" },
      ];
    } else if (user.rol === "Recepcionista") {
      return [
        { to: "/recepcion", icon: Receipt, label: "Recepción de Estudios" },
        { to: "/pacientes", icon: UserPlus, label: "Pacientes" },
      ];
    } else if (user.rol === "Medico") {
      return [{ to: "/resultados", icon: Stethoscope, label: "Resultados" }];
    } else if (user.rol === "Estadistica") {
      return [{ to: "/estadistica", icon: FileBarChart, label: "Reportes" }];
    }
    return [];
  };

  const menuItems = getMenuItems();

  return (
    <div className="min-h-screen bg-slate-50 flex">
      <aside
        className="w-64 bg-white border-r border-slate-200 flex flex-col"
        data-testid="sidebar"
      >
        <div className="p-6 border-b border-slate-200">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-primary-600 flex items-center justify-center">
              <Activity className="h-5 w-5 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">Patología</h1>
              <p className="text-xs text-slate-500">{user.rol}</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-4 space-y-2">
          {menuItems.map((item) => (
            <NavItem
              key={item.to}
              to={item.to}
              icon={item.icon}
              label={item.label}
              active={location.pathname === item.to}
            />
          ))}
        </nav>

        <div className="p-4 border-t border-slate-200">
          <div className="mb-3 p-3 bg-slate-50 rounded-lg">
            <p className="text-xs font-medium text-slate-900">{user.nombre}</p>
            <p className="text-xs text-slate-500">{user.email}</p>
          </div>
          <Button
            variant="outline"
            className="w-full justify-start text-red-600 hover:bg-red-50 hover:text-red-700 border-red-200"
            onClick={logout}
            data-testid="logout-button"
          >
            <LogOut className="mr-2 h-4 w-4" />
            Cerrar Sesión
          </Button>
        </div>
      </aside>

      <main className="flex-1 overflow-auto">
        <div className="max-w-7xl mx-auto p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
};
