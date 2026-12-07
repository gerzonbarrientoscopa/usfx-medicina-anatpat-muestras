const INSTITUCION = "Universidad Mayor, Real y Pontificia de San Francisco Xavier de Chuquisaca";
const INSTITUTO = "Instituto de Anatomía Patológica";

const escaparHTML = (valor) =>
  String(valor ?? "").replace(/[&<>"']/g, (caracter) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  })[caracter]);

const valorOTraza = (valor) => (valor === null || valor === undefined || valor === "" ? "—" : valor);
const aMayusculas = (valor) => String(valor ?? "").toLocaleUpperCase("es");

const filaCampo = (etiqueta, valor, claseCSS = "") => `
  <div class="field-row ${claseCSS}">
    <div class="field-label">${escaparHTML(etiqueta)}</div>
    <div class="field-value">${escaparHTML(valorOTraza(valor))}</div>
  </div>`;

const filaNarrativa = (etiqueta, valor, enfasis = false) => `
  <section class="narrative ${enfasis ? "narrative-emphasis" : ""}">
    <h2>${escaparHTML(etiqueta)}</h2>
    <div class="narrative-value">${escaparHTML(valorOTraza(valor))}</div>
  </section>`;

const comoArreglo = (valor) => (Array.isArray(valor) ? valor : []);

function normalizarTipo(resultado) {
  const tipoEstudioNormalizado = resultado.tipoEstudio ?? resultado.tipo_estudio ?? resultado.tipo ?? resultado.estudio?.tipo;
  return /citolog/i.test(String(tipoEstudioNormalizado ?? "")) ? "citologia" : "biopsia";
}

function obtenerNombrePaciente(resultado, paciente) {
  const nombreDirecto = resultado.nombrePaciente ?? resultado.nombre_paciente ?? paciente.nombre;
  if (nombreDirecto) return nombreDirecto;
  return [paciente.apellido_paterno, paciente.apellido_materno, paciente.nombres]
    .filter(Boolean)
    .join(" ");
}

function marcadoBethesda(resultado) {
  const opciones = comoArreglo(resultado.bethesdaOpciones ?? resultado.bethesda_opciones ?? resultado.opcionesBethesda);
  const valorSeleccionado = resultado.bethesdaSeleccionados ?? resultado.bethesda_seleccionados ?? resultado.bethesda;
  const seleccionados = new Set(Array.isArray(valorSeleccionado) ? valorSeleccionado.map(String) : valorSeleccionado ? [String(valorSeleccionado)] : []);

  if (!opciones.length && seleccionados.size) {
    return `<div class="bethesda-list">${Array.from(seleccionados).map((elemento) => `
      <span class="bethesda-option is-selected">${escaparHTML(elemento)}</span>`).join("")}</div>`;
  }
  if (!opciones.length) return '<div class="muted-value">Sin opciones Bethesda registradas</div>';

  return `<div class="bethesda-grid">${opciones.map((opcion) => {
    const identificador = opcion?.id ?? opcion?.value ?? opcion?.tipo ?? "";
    const etiqueta = opcion?.tipo ?? opcion?.nombre ?? opcion?.label ?? identificador;
    const estaSeleccionado = seleccionados.has(String(identificador)) || seleccionados.has(String(etiqueta));
    return `<div class="bethesda-option ${estaSeleccionado ? "is-selected" : ""}">
      <span class="checkbox" aria-hidden="true">${estaSeleccionado ? "X" : ""}</span>
      <span>${escaparHTML(etiqueta)}</span>
    </div>`;
  }).join("")}</div>`;
}

function etiquetaFlora(resultado) {
  const floraSeleccionada = resultado.floraMicrobiana ?? resultado.flora_microbiana ??
    resultado.floraSeleccionada ?? resultado.flora_seleccionada;
  if (typeof floraSeleccionada === "string" || typeof floraSeleccionada === "number") return floraSeleccionada;
  if (floraSeleccionada && typeof floraSeleccionada === "object") return floraSeleccionada.tipo ?? floraSeleccionada.nombre ?? floraSeleccionada.label ?? "";
  const opciones = comoArreglo(resultado.tiposFlora ?? resultado.tipos_flora ?? resultado.floraOpciones);
  const identificadorSeleccionado = resultado.flora_microbiana_id ?? resultado.floraMicrobianaId;
  return opciones.find((elemento) => String(elemento.id) === String(identificadorSeleccionado))?.tipo ?? "";
}

export function generarHTMLResultado(resultado = {}) {
  const paciente = resultado.paciente && typeof resultado.paciente === "object" ? resultado.paciente : {};
  const estudio = resultado.estudio && typeof resultado.estudio === "object" ? resultado.estudio : {};
  const tipo = normalizarTipo(resultado);
  const codigo = resultado.codigo ?? estudio.codigo ?? "";
  const nombre = obtenerNombrePaciente(resultado, paciente);
  const sexo = resultado.sexo ?? paciente.sexo ?? "";
  const edad = resultado.edad ?? "";
  const solicitante = resultado.solicitante ?? resultado.medico_solicitante ?? estudio.medico_solicitante ?? "";
  const procedencia = resultado.procedencia ?? resultado.centro_salud?.nombre ?? resultado.centroSalud?.nombre ?? "";
  const material = resultado.material ?? resultado.muestra?.nombre ?? "";
  const fechaRecepcion = resultado.fechaRecepcion ?? resultado.fecha_recepcion ?? resultado.fecha ?? estudio.fecha_recepcion ?? "";
  const fechaInforme = resultado.fechaInforme ?? resultado.fecha_informe ?? resultado.hoy ?? "";
  const titulo = tipo === "citologia" ? "Examen citopatológico" : "Examen anatomopatológico";

  const filasIdentidad = tipo === "biopsia"
    ? `<div class="identity-grid">
        ${filaCampo("Paciente", aMayusculas(nombre), "patient-name")}
        ${filaCampo("Sexo", sexo)}
        ${filaCampo("Edad", edad)}
        ${filaCampo("Médico solicitante", aMayusculas(solicitante), "wide")}
        ${filaCampo("Fecha de recepción", fechaRecepcion)}
        ${filaCampo("Procedencia", aMayusculas(procedencia), "wide")}
      </div>`
    : `<div class="identity-grid">
        ${filaCampo("Paciente", aMayusculas(nombre), "patient-name")}
        ${filaCampo("Sexo", sexo)}
        ${filaCampo("Edad", edad)}
        ${filaCampo("Médico solicitante", aMayusculas(solicitante), "wide")}
        ${filaCampo("Procedencia", aMayusculas(procedencia), "wide")}
        ${filaCampo("Recepción", fechaRecepcion)}
        ${filaCampo("Fecha de informe", fechaInforme)}
        ${filaCampo("Muestra", resultado.resultadoMuestra === "Satisfactorio" ? "Satisfactoria" : resultado.resultadoMuestra === "Insatisfactorio" ? "Insatisfactoria" : resultado.resultadoMuestra ?? "")}
        ${filaCampo("Causa de muestra insatisfactoria", resultado.causaInsatisfactorio ?? resultado.causa_insatisfactorio ?? "", "wide")}
      </div>`;

  const cuerpoInforme = tipo === "biopsia"
    ? `<div class="section-heading">Datos del estudio</div>
       ${filaCampo("Material (naturaleza de la muestra)", aMayusculas(material), "wide")}
       <div class="clinical-fields">
         ${filaNarrativa("Diagnóstico clínico", resultado.diagnostico_clinico)}
         ${filaNarrativa("Examen macroscópico", resultado.examen_macroscopico)}
         ${filaNarrativa("Examen microscópico", resultado.examen_microscopico)}
         ${filaNarrativa("Diagnóstico", resultado.diagnostico, true)}
       </div>`
    : `<div class="section-heading">Evaluación citológica</div>
       ${filaNarrativa("Datos clínicos", resultado.datosClinicosValue ?? resultado.diagnostico_clinico)}
       <section class="bethesda-section">
         <h2>Clasificación Bethesda</h2>
         ${marcadoBethesda(resultado)}
       </section>
       ${filaCampo("Flora microbiana", aMayusculas(etiquetaFlora(resultado)), "wide")}
       ${filaNarrativa("Resultado", resultado.diagnostico, true)}
       ${filaNarrativa("Sugerencia", resultado.sugerencias ?? resultado.sugerencia)}`;

  const firma = tipo === "citologia" ? "Citotecnólogo(a)" : "Médico patólogo";

  return `<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escaparHTML(titulo)} — ${escaparHTML(codigo)}</title>
<style>
  @page { size: letter; margin: 0.25in; }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; }
  body { color: #252a2d; font-family: Georgia, "Times New Roman", serif; font-size: 11pt; line-height: 1.42; }
  .report { width: 100%; max-width: 7.9in; min-height: 5.25in; margin: 0 auto; padding: 0.22in 0.25in; border: 1px solid #7a2035; }
  .header { display: flex; justify-content: space-between; align-items: center; gap: 18px; border-bottom: 2px solid #7a2035; padding: 0 0 12px; margin-bottom: 13px; }
  .institution { min-width: 0; }
  .institution h1 { margin: 0 0 4px; color: #1d3557; font-size: 15pt; line-height: 1.2; font-weight: 700; }
  .institution h2 { margin: 0; color: #7a2035; font-size: 12pt; font-weight: 700; }
  .institution p { margin: 4px 0 0; color: #555c60; font: 8.5pt/1.3 Georgia, "Times New Roman", serif; letter-spacing: .08em; text-transform: uppercase; }
  .code-box { flex: 0 0 auto; text-align: right; }
  .code-label { color: #62686b; font: 8pt/1.4 Arial, sans-serif; letter-spacing: .12em; text-transform: uppercase; }
  .code-value { color: #7a2035; font-size: 20pt; line-height: 1.1; font-weight: 700; overflow-wrap: anywhere; }
  .title-bar { margin: 0 0 12px; padding: 6px 10px; background: #f1eeea; color: #252a2d; text-align: center; font-size: 13pt; line-height: 1.2; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
  .identity-grid { display: grid; grid-template-columns: 1.55fr .72fr .55fr; column-gap: 15px; }
  .field-row { min-width: 0; display: flex; justify-content: space-between; align-items: baseline; gap: 12px; padding: 5px 0; border-bottom: 1px dotted #c8c3be; }
  .field-row.wide { grid-column: 1 / -1; }
  .field-label { flex: 0 0 auto; color: #5b6266; font: 700 8pt/1.35 Arial, sans-serif; letter-spacing: .04em; text-transform: uppercase; }
  .field-value { min-width: 0; text-align: right; overflow-wrap: anywhere; }
  .patient-name .field-value { font-weight: 700; }
  .section-heading { margin: 13px 0 6px; padding-bottom: 4px; border-bottom: 1px solid #7a2035; color: #7a2035; font-size: 9pt; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
  .clinical-fields { margin-top: 10px; border: 1px solid #c8c3be; }
  .narrative { padding: 9px 10px; border-bottom: 1px solid #d8d4cf; break-inside: auto; }
  .narrative:last-child { border-bottom: 0; }
  .narrative h2, .bethesda-section h2 { margin: 0 0 5px; color: #41494d; font: 700 8.5pt/1.3 Arial, sans-serif; letter-spacing: .045em; text-transform: uppercase; }
  .narrative-value { white-space: pre-wrap; overflow-wrap: anywhere; text-align: justify; }
  .narrative-emphasis { border-left: 3px solid #7a2035; background: #f8f6f3; }
  .narrative-emphasis .narrative-value { font-weight: 700; }
  .bethesda-section { margin: 11px 0; padding: 9px 10px; border: 1px solid #a9a39e; }
  .bethesda-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .bethesda-list { display: flex; flex-wrap: wrap; gap: 6px; }
  .bethesda-option { display: flex; align-items: flex-start; gap: 6px; padding: 5px 7px; border: 1px solid #d1ccc7; font-size: 9.5pt; overflow-wrap: anywhere; }
  .bethesda-option.is-selected { border-color: #7a2035; background: #f7f1f2; font-weight: 700; }
  .checkbox { flex: 0 0 13px; width: 13px; height: 13px; border: 1px solid #555; text-align: center; font: 700 9px/12px Arial, sans-serif; }
  .muted-value { color: #62686b; font-style: italic; }
  .signature-footer { display: flex; justify-content: space-between; align-items: flex-end; gap: 20px; margin-top: 34px; break-inside: avoid; }
  .signature { min-width: 190px; text-align: center; color: #41494d; font-size: 9pt; }
  .signature-line { margin-bottom: 5px; border-top: 1px solid #252a2d; }
  .signature small { font-size: 8pt; }
  .place-date { text-align: right; }
  @media screen {
    body { padding: 20px; background: #f0efed; }
    .report { background: #fff; box-shadow: 0 3px 16px rgba(40, 35, 32, .12); }
  }
  @media print {
    html, body { width: auto; min-height: 0; }
    body { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    .report { width: 100%; max-width: none; min-height: 5.25in; height: auto; margin: 0; box-shadow: none; }
    .field-row, .bethesda-option { break-inside: avoid; }
    .clinical-fields, .bethesda-section { overflow: visible; }
  }
  @media (max-width: 600px) {
    .report { padding: 18px; }
    .header { align-items: flex-start; }
    .institution h1 { font-size: 12pt; }
    .code-value { font-size: 16pt; }
    .identity-grid { grid-template-columns: 1fr 1fr; }
    .field-row.wide { grid-column: 1 / -1; }
    .signature-footer { flex-direction: column-reverse; align-items: stretch; }
    .place-date { text-align: left; }
  }
</style>
</head>
<body>
  <main class="report">
    <header class="header">
      <div class="institution">
        <h1>${escaparHTML(INSTITUCION)}</h1>
        <h2>${escaparHTML(INSTITUTO)}</h2>
        <p>Facultad de Medicina · Sucre, Bolivia</p>
      </div>
      <div class="code-box">
        <div class="code-label">Código del estudio</div>
        <div class="code-value">${escaparHTML(valorOTraza(codigo))}</div>
      </div>
    </header>
    <div class="title-bar">${escaparHTML(titulo)}</div>
    ${filasIdentidad}
    ${cuerpoInforme}
    <footer class="signature-footer">
      <div class="signature">
        <div class="signature-line"></div>
        <strong>${escaparHTML(firma)}</strong><br>
        <small>${escaparHTML(INSTITUTO)}<br>U.M.R.P.S.F.X.CH.</small>
      </div>
      <div class="place-date">Sucre${fechaInforme ? `, ${escaparHTML(fechaInforme)}` : ""}</div>
    </footer>
  </main>
</body>
</html>`;
}

export function imprimirResultado(resultado) {
  if (typeof window === "undefined" || typeof window.open !== "function") return;
  const ventanaImpresion = window.open("", "PRINT", "height=800,width=900");
  if (!ventanaImpresion) return;
  ventanaImpresion.document.write(generarHTMLResultado(resultado));
  ventanaImpresion.document.close();
  ventanaImpresion.focus();
  if (typeof ventanaImpresion.print === "function") {
    setTimeout(() => ventanaImpresion.print(), 250);
  }
}
