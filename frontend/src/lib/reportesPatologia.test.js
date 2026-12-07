import {
  construirFilasHojaCalculo,
  construirFilasTablaReporte,
} from "./reportRows";
import { construirFilasPDF } from "./reportPdfRows";
import {
  construirSeccionesReporte,
  resumirSeccionesReporte,
} from "./reportSections";

const estudioPrueba = {
  codigo: "B-0001-2026",
  tipo_estudio: "Biopsia",
  fecha_recepcion: "2026-12-07",
  paciente: "Paciente de prueba",
  muestra: "Muestra de prueba",
  centro_salud: "Centro de prueba",
  cod_factura_centro: "F-101",
  cantidad: 2,
  precio_unitario: 15.5,
  total: 31,
  registrador_id: "8",
  registrador_nombre: "Médico de prueba",
  resultado_finalizado: true,
};

test("prepara filas de tabla, PDF y hoja de cálculo con datos de Patología", () => {
  const reporte = { estudios: [estudioPrueba], totales: { estudios: 1, cantidad: 2, monto: 31 } };
  const filasTabla = construirFilasTablaReporte(reporte);
  const filasPDF = construirFilasPDF(filasTabla);
  const hojaCalculo = construirFilasHojaCalculo(filasTabla);

  expect(filasTabla).toHaveLength(1);
  expect(filasTabla[0].codigo).toBe("B-0001-2026");
  expect(filasPDF[0]).toContain("Paciente de prueba");
  expect(hojaCalculo.encabezados).toContain("Registrador");
  expect(hojaCalculo.filas[0]).toContain(31);
});

test("resume biopsias y citologías sin mezclar tipos de estudio", () => {
  const reporte = {
    estudios: [
      estudioPrueba,
      { ...estudioPrueba, codigo: "C-0001-2026", tipo_estudio: "Citologia", total: 12 },
    ],
    totales: { estudios: 2, cantidad: 4, monto: 43 },
  };
  const secciones = construirSeccionesReporte(reporte);
  const resumen = resumirSeccionesReporte(secciones, reporte.totales);

  expect(resumen.conteo).toBe(2);
  expect(resumen.biopsias.conteo).toBe(1);
  expect(resumen.citologias.conteo).toBe(1);
  expect(resumen.monto).toBe(43);
});
