import { generarHTMLResultado, imprimirResultado } from "./ResultadoPrint";

afterEach(() => {
  jest.restoreAllMocks();
});

test("define impresión carta vertical usando toda la hoja", () => {
  const htmlResultado = generarHTMLResultado({});

  expect(htmlResultado).toMatch(/@page\s*\{\s*size:\s*letter portrait;\s*margin:\s*0;/);
  expect(htmlResultado).toMatch(/\.report\s*\{[^}]*min-height:\s*11in;/);
  expect(htmlResultado).toMatch(/\.signature-footer\s*\{[^}]*margin-top:\s*2cm;/);
});

test.each([
  ["Biopsia", "Examen anatomopatológico"],
  ["Citología", "Examen citopatológico"],
])("construye el informe para %s con título y código", (tipoEstudio, tituloEsperado) => {
  const htmlResultado = generarHTMLResultado({ tipoEstudio, codigo: "BX-2025-0184" });

  expect(htmlResultado).toContain(tituloEsperado);
  expect(htmlResultado).toContain("BX-2025-0184");
  expect(htmlResultado).toContain("Universidad Mayor, Real y Pontificia de San Francisco Xavier de Chuquisaca");
  expect(htmlResultado).toContain("Instituto de Anatomía Patológica");
});

test("imprime biopsia con fechas cortas, etiquetas resaltadas y datos completos", () => {
  const htmlResultado = generarHTMLResultado({
    tipoEstudio: "Biopsia",
    codigo: "B-31",
    paciente: { apellido_paterno: "Rojas", apellido_materno: "Lima", nombres: "Ana", sexo: "Femenino" },
    edad: "42 años",
    solicitante: "Dra. Elena Paz",
    fecha: "12 de marzo de 2025",
    procedencia: "Hospital Santa Bárbara",
    material: "Piel de antebrazo",
    diagnostico_clinico: "Lesión pigmentada",
    examen_macroscopico: "Fragmento de tejido",
    examen_microscopico: "Arquitectura conservada",
    diagnostico: "Nevus melanocítico benigno",
    sugerencias: "Evaluar márgenes.",
    fechaInforme: "10 de diciembre de 2026",
    finalizado_por_nombre: "Dra. Laura Salinas",
    finalizado_por_cargo: "Médico Patólogo",
  });

  ["ROJAS LIMA ANA", "Femenino", "42 años", "DRA. ELENA PAZ", "12/03/2025",
    "HOSPITAL SANTA BÁRBARA", "10/12/2026", "PIEL DE ANTEBRAZO", "Lesión pigmentada",
    "Fragmento de tejido", "Arquitectura conservada", "Nevus melanocítico benigno",
    "Notas", "Evaluar márgenes.", "Dra. Laura Salinas", "MÉDICO PATÓLOGO"]
    .forEach((valor) => expect(htmlResultado).toContain(valor));
  expect(htmlResultado).toMatch(/\.field-label\s*\{[^}]*font:\s*600 11px/);
  expect(htmlResultado).toMatch(/\.field-label::after\s*\{\s*content:\s*":";/);
  expect(htmlResultado).toMatch(/\.field-row\s*\{[^}]*justify-content:\s*flex-start/);
  expect(htmlResultado).toMatch(/\.field-value\s*\{[^}]*text-align:\s*left/);
  expect(htmlResultado).toContain("grid-template-columns: 1.55fr .72fr .55fr");
  expect(htmlResultado).not.toMatch(/\.patient-name\s+\.field-value\s*\{[^}]*font-weight:\s*700/);
  expect(htmlResultado.indexOf("Dra. Laura Salinas")).toBeLessThan(
    htmlResultado.indexOf("MÉDICO PATÓLOGO"),
  );
  expect(htmlResultado.indexOf("MÉDICO PATÓLOGO")).toBeLessThan(
    htmlResultado.indexOf("Instituto de Anatomía Patológica<br>U.M.R.P.S.F.X.CH."),
  );
});

test("imprime Bethesda y flora seleccionada en citología", () => {
  const htmlResultado = generarHTMLResultado({
    tipoEstudio: "Citología",
    codigo: "C-88",
    nombrePaciente: "María Solís",
    sexo: "Femenino",
    edad: "36",
    solicitante: "Dr. Salazar",
    procedencia: "Centro de Salud Central",
    fechaRecepcion: "2 de abril de 2025",
    fechaInforme: "4 de abril de 2025",
    resultadoMuestra: "Satisfactorio",
    causaInsatisfactorio: "",
    datosClinicosValue: "Control anual",
    bethesdaOpciones: [{ id: 1, tipo: "Negativo para lesión intraepitelial" }, { id: 2, tipo: "ASC-US" }],
    bethesdaSeleccionados: [2],
    floraMicrobiana: "Flora bacilar",
    diagnostico: "Cambios celulares benignos",
    sugerencias: "Control según protocolo.",
  });

  ["MARÍA SOLÍS", "Femenino", "36", "02/04/2025", "04/04/2025",
    "Satisfactoria", "Control anual", "Negativo para lesión intraepitelial", "ASC-US",
    "Flora microbiana", "FLORA BACILAR", "Causa de muestra insatisfactoria",
    "Cambios celulares benignos", "Control según protocolo."]
    .forEach((valor) => expect(htmlResultado).toContain(valor));
  expect(htmlResultado).toMatch(/ASC-US<\/span>|ASC-US/);
  expect(htmlResultado).toContain('class="bethesda-option is-selected"');
  expect(htmlResultado).toMatch(/class="field-row wide">\s*<div class="field-label">Muestra<\/div>/);
  expect(htmlResultado).toMatch(/class="narrative[^"]*">\s*<h2>Flora microbiana<\/h2>/);
  const ordenCampos = [
    "Paciente",
    "Sexo",
    "Edad",
    "Médico solicitante",
    "Fecha de recepción",
    "Procedencia",
    "Fecha de informe",
    "Muestra",
  ].map((etiqueta) => htmlResultado.indexOf(`<div class="field-label">${etiqueta}</div>`));
  expect(ordenCampos).toEqual([...ordenCampos].sort((a, b) => a - b));
  expect(htmlResultado).toContain("min-height: .68in");
  expect(htmlResultado.indexOf('class="generated-meta"')).toBeLessThan(
    htmlResultado.indexOf('class="signature"'),
  );
});

test("muestra el pie de impresión de Patología con fecha y hora", () => {
  const htmlResultado = generarHTMLResultado({ tipoEstudio: "Biopsia" });

  expect(htmlResultado).toContain("Generado: ");
  expect(htmlResultado).toContain("Sistema de Anatomía Patológica USFX");
  expect(htmlResultado).toMatch(/Generado: \d{2}\/\d{2}\/\d{4}/);
});

test("escapa contenido dinámico y preserva saltos de línea en campos narrativos", () => {
  const htmlResultado = generarHTMLResultado({
    tipoEstudio: "Biopsia",
    codigo: '<img src=x onerror="alert(1)">',
    diagnostico_clinico: "Primera línea <script>alert('x')</script>\nSegunda & última",
  });

  expect(htmlResultado).toContain("&lt;img src=x onerror=&quot;alert(1)&quot;&gt;");
  expect(htmlResultado).toContain("Primera línea &lt;script&gt;alert(&#039;x&#039;)&lt;/script&gt;\nSegunda &amp; última");
  expect(htmlResultado).not.toContain("<script>alert");
  expect(htmlResultado).toContain("white-space: pre-wrap");
});

test("los textos clínicos largos crecen y no se recortan ni ocultan", () => {
  const textoLargo = `Hallazgo microscópico detallado. ${"Descripción histológica extensa con márgenes y arquitectura preservados. ".repeat(180)}`;
  const htmlResultado = generarHTMLResultado({
    tipoEstudio: "Biopsia",
    examen_microscopico: textoLargo,
    diagnostico: textoLargo,
  });

  expect(htmlResultado).toContain(textoLargo);
  expect(htmlResultado).toMatch(/\.report\s*\{[^}]*height:\s*auto;/);
  expect(htmlResultado).not.toMatch(/(?:\.report|\.narrative-value|\.clinical-fields)\s*\{[^}]*overflow:\s*hidden/);
  expect(htmlResultado).toContain("overflow-wrap: anywhere");
});

test("abre una ventana, escribe el informe y solicita impresión", () => {
  const solicitarImpresion = jest.fn();
  const ventanaImpresion = {
    document: { write: jest.fn(), close: jest.fn() },
    focus: jest.fn(),
    print: solicitarImpresion,
  };
  jest.spyOn(window, "open").mockReturnValue(ventanaImpresion);
  jest.useFakeTimers();

  imprimirResultado({ tipoEstudio: "Biopsia", codigo: "B-100" });

  expect(ventanaImpresion.document.write).toHaveBeenCalledWith(expect.stringContaining("B-100"));
  expect(ventanaImpresion.document.close).toHaveBeenCalled();
  expect(ventanaImpresion.focus).toHaveBeenCalled();
  jest.advanceTimersByTime(250);
  expect(solicitarImpresion).toHaveBeenCalledTimes(1);
  jest.useRealTimers();
});
