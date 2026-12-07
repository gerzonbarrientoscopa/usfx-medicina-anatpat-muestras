import React from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import {
  Building2,
  ClipboardList,
  FileBarChart,
  FileText,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  Microscope,
  ScanLine,
  Stethoscope,
  UserPlus,
  Users,
} from "lucide-react";

const NAV_BY_ROLE = {
  Administrador: [
    { to: "/dashboard", icon: LayoutDashboard, label: "Panel general" },
    { section: "Gestión clínica" },
    { to: "/usuarios", icon: Users, label: "Usuarios" },
    { to: "/tipos-muestras", icon: FlaskConical, label: "Tipos de muestras" },
    { to: "/centros-salud", icon: Building2, label: "Centros de salud" },
    { to: "/pacientes", icon: UserPlus, label: "Pacientes" },
    { to: "/tipos-flora", icon: Microscope, label: "Flora microbiana" },
    { to: "/diagnosticos", icon: ClipboardList, label: "Diagnósticos" },
    { to: "/bethesda", icon: FileText, label: "Sistema Bethesda" },
  ],
  Recepcionista: [
    { to: "/recepcion", icon: ScanLine, label: "Recepción de estudios" },
    { to: "/pacientes", icon: UserPlus, label: "Pacientes" },
  ],
  Medico: [{ to: "/resultados", icon: Stethoscope, label: "Resultados" }],
  Estadistica: [{ to: "/estadistica", icon: FileBarChart, label: "Estadística" }],
};

export function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const items = NAV_BY_ROLE[user?.rol] || [];
  const today = new Intl.DateTimeFormat("es-BO", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(new Date());

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div
      className="min-h-[100dvh] flex flex-col md:flex-row"
      style={{ background: "#f5f4f1", color: "#28333b" }}
    >
      <aside
        className="w-full shrink-0 flex flex-col md:w-64 md:min-h-[100dvh]"
        style={{
          background: "#fffefa",
          borderRight: "1px solid #e2dfd8",
          borderBottom: "1px solid #e2dfd8",
        }}
        data-testid="app-sidebar"
      >
        <div
          className="px-5 py-5 border-b flex items-center gap-3"
          style={{ borderColor: "#e8e5de" }}
        >
          <div
            className="flex h-10 w-10 shrink-0 items-center justify-center text-white"
            style={{ background: "#7d2d3b" }}
          >
            <Microscope size={21} strokeWidth={1.5} />
          </div>
          <div className="leading-tight">
            <div
              className="font-serif-display text-base font-semibold"
              style={{ color: "#243747" }}
            >
              USFX
            </div>
            <div
              className="mt-1 text-[10px] uppercase tracking-[0.18em]"
              style={{ color: "#777c7b" }}
            >
              Anatomía patológica
            </div>
          </div>
          <div className="ml-auto hidden md:block">
            <span
              className="inline-flex h-2 w-2 rounded-full"
              style={{ background: "#698779" }}
              aria-label="Sesión activa"
            />
          </div>
        </div>

        <nav
          className="flex flex-1 gap-1 overflow-x-auto px-3 py-3 md:block md:overflow-y-auto md:py-4"
          aria-label="Navegación de Patología"
        >
          {items.map((item, index) =>
            item.section ? (
              <div
                key={`section-${index}`}
                className="hidden px-3 pb-2 pt-5 text-[10px] font-semibold uppercase tracking-[0.16em] md:block"
                style={{ color: "#8a8e8c" }}
              >
                {item.section}
              </div>
            ) : (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/dashboard"}
                className={({ isActive }) =>
                  `flex shrink-0 items-center gap-3 rounded-sm px-3 py-2.5 text-[13px] transition-colors md:mb-1 ${
                    isActive ? "font-semibold" : "font-medium"
                  }`
                }
                style={({ isActive }) => ({
                  color: isActive ? "#7d2d3b" : "#606b70",
                  background: isActive ? "#f4e9e8" : "transparent",
                })}
                data-testid={`nav-${item.to.replace("/", "") || "home"}`}
              >
                <item.icon size={17} strokeWidth={1.7} />
                <span>{item.label}</span>
              </NavLink>
            ),
          )}
        </nav>

        <div
          className="hidden border-t p-3 md:block"
          style={{ borderColor: "#e8e5de" }}
        >
          <div className="px-2 pb-3">
            <div className="truncate text-sm font-medium" style={{ color: "#28333b" }}>
              {user?.nombre || "Usuario"}
            </div>
            <div className="mt-1 text-xs" style={{ color: "#777c7b" }}>
              {user?.rol}
            </div>
            <div className="mt-1 truncate text-xs" style={{ color: "#8a8e8c" }}>
              {user?.email}
            </div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-sm px-3 py-2.5 text-left text-[13px] font-medium transition-colors hover:bg-[#f4e9e8]"
            style={{ color: "#7d2d3b" }}
            data-testid="logout-button"
          >
            <LogOut size={16} strokeWidth={1.7} />
            <span>Cerrar sesión</span>
          </button>
        </div>
        <div
          className="flex items-center justify-between border-t px-4 py-2 md:hidden"
          style={{ borderColor: "#e8e5de" }}
        >
          <div className="min-w-0">
            <span className="text-xs font-semibold">{user?.nombre || "Usuario"}</span>
            <span className="ml-2 text-xs" style={{ color: "#777c7b" }}>
              {user?.rol}
            </span>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="flex shrink-0 items-center gap-2 px-2 py-1 text-xs"
            style={{ color: "#7d2d3b" }}
            data-testid="logout-button-mobile"
          >
            <LogOut size={15} /> Salir
          </button>
        </div>
      </aside>

      <main className="min-w-0 flex-1 overflow-x-hidden">
        <header
          className="flex min-h-[68px] items-center justify-between gap-4 border-b px-5 md:px-8"
          style={{ background: "#fffefa", borderColor: "#e2dfd8" }}
        >
          <div className="min-w-0">
            <div
              className="truncate text-[10px] uppercase tracking-[0.14em]"
              style={{ color: "#777c7b" }}
            >
              Universidad Mayor, Real y Pontificia de San Francisco Xavier
            </div>
            <div className="mt-1 text-xs font-medium" style={{ color: "#7d2d3b" }}>
              Servicio de Anatomía Patológica · {user?.rol}
            </div>
          </div>
          <time
            className="hidden shrink-0 text-xs capitalize sm:block"
            style={{ color: "#777c7b" }}
          >
            {today}
          </time>
        </header>
        <div className="mx-auto max-w-[1440px] p-4 sm:p-6 lg:p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
