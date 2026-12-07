import React from "react";
import { AlertTriangle, Clock3 } from "lucide-react";

export default function PaginaErrorAccesoInstitucional({ error }) {
  const enlaceCaducado = error?.tipo === "expired";
  const verificacionNoDisponible = error?.tipo === "unavailable";
  const Icono = enlaceCaducado ? Clock3 : AlertTriangle;
  const titulo = enlaceCaducado
    ? "Enlace caducado"
    : verificacionNoDisponible
      ? "No se pudo verificar el acceso"
      : "Acceso no autorizado";
  const descripcion = enlaceCaducado
    ? "El enlace institucional venció. Vuelva al portal institucional e ingrese nuevamente para generar un enlace vigente."
    : verificacionNoDisponible
      ? "No fue posible verificar el enlace en este momento. Intente nuevamente desde el portal institucional."
      : "El enlace está incompleto o no corresponde a un usuario habilitado. Solicite un nuevo acceso desde el portal institucional.";

  return (
    <main
      className="flex min-h-screen items-center justify-center bg-[#f7f5f0] px-4 py-12"
      data-testid="error-acceso-institucional"
    >
      <section
        className="w-full max-w-md border border-[#dedbd3] bg-[#fffefa] px-8 py-10 text-center"
        aria-labelledby="titulo-error-acceso-institucional"
      >
        <div
          className="mx-auto mb-5 flex h-16 w-16 items-center justify-center bg-[#7d2d3b] text-white"
          aria-hidden="true"
        >
          <Icono size={30} strokeWidth={1.7} />
        </div>
        <div className="mb-2 text-[10px] font-semibold uppercase tracking-[0.2em] text-[#7d2d3b]">
          Acceso institucional
        </div>
        <h1
          id="titulo-error-acceso-institucional"
          className="font-serif text-3xl leading-tight text-[#243747]"
        >
          {titulo}
        </h1>
        <p className="mt-4 text-sm leading-relaxed text-[#697276]">
          {descripcion}
        </p>
      </section>
    </main>
  );
}
