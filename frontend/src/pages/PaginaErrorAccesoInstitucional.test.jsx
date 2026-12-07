import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import PaginaErrorAccesoInstitucional from "./PaginaErrorAccesoInstitucional";

test("indica cuando el enlace institucional caducó", () => {
  const html = renderToStaticMarkup(
    <PaginaErrorAccesoInstitucional error={{ tipo: "expired" }} />,
  );

  expect(html).toContain("Enlace caducado");
  expect(html).toContain("Vuelva al portal institucional");
});

test("muestra un mensaje de verificación temporalmente no disponible", () => {
  const html = renderToStaticMarkup(
    <PaginaErrorAccesoInstitucional error={{ tipo: "unavailable" }} />,
  );

  expect(html).toContain("No se pudo verificar el acceso");
});

test("rechaza enlaces incompletos o sin usuario habilitado", () => {
  const html = renderToStaticMarkup(
    <PaginaErrorAccesoInstitucional error={{ tipo: "unauthorized" }} />,
  );

  expect(html).toContain("Acceso no autorizado");
});
