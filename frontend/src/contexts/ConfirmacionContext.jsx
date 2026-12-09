import React, {
  createContext,
  useCallback,
  useContext,
  useRef,
  useState,
} from "react";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";

const ContextoConfirmacion = createContext(null);

export function ConfirmacionProvider({ children }) {
  const [solicitud, setSolicitud] = useState(null);
  const resolverActual = useRef(null);

  const resolver = useCallback((confirmado) => {
    const resolverPendiente = resolverActual.current;
    resolverActual.current = null;
    setSolicitud(null);
    resolverPendiente?.(confirmado);
  }, []);

  const confirmar = useCallback((opciones) => {
    if (resolverActual.current) {
      resolverActual.current(false);
    }

    return new Promise((resolve) => {
      resolverActual.current = resolve;
      setSolicitud({
        titulo: opciones.titulo || "Confirmar acción",
        descripcion:
          opciones.descripcion || "¿Deseas continuar con esta acción?",
        textoConfirmar: opciones.textoConfirmar || "Sí, continuar",
        textoCancelar: opciones.textoCancelar || "Cancelar",
        destructiva: opciones.destructiva === true,
      });
    });
  }, []);

  return (
    <ContextoConfirmacion.Provider value={confirmar}>
      {children}
      <AlertDialog
        open={Boolean(solicitud)}
        onOpenChange={(abierto) => {
          if (!abierto) resolver(false);
        }}
      >
        <AlertDialogContent
          className="rounded-sm border-[#e2dfd8] bg-[#fffefa]"
          style={{ color: "#28333b" }}
        >
          <AlertDialogHeader>
            <AlertDialogTitle className="font-serif-display text-2xl">
              {solicitud?.titulo}
            </AlertDialogTitle>
            <AlertDialogDescription className="leading-6 text-[#626d71]">
              {solicitud?.descripcion}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel className="mt-2 rounded-sm border-[#dedbd4] bg-[#f8f7f3] sm:mt-0">
              {solicitud?.textoCancelar || "Cancelar"}
            </AlertDialogCancel>
            <AlertDialogAction
              className="rounded-sm text-white hover:opacity-90"
              style={{
                backgroundColor: solicitud?.destructiva ? "#a33a3a" : "#7d2d3b",
              }}
              onClick={() => resolver(true)}
            >
              {solicitud?.textoConfirmar || "Sí, continuar"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </ContextoConfirmacion.Provider>
  );
}

export function useConfirmacion() {
  const confirmar = useContext(ContextoConfirmacion);
  if (!confirmar) {
    throw new Error(
      "useConfirmacion debe usarse dentro de ConfirmacionProvider.",
    );
  }
  return confirmar;
}
