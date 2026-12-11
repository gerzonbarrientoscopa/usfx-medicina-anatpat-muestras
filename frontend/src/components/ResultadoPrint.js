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
const MESES = [
  "enero",
  "febrero",
  "marzo",
  "abril",
  "mayo",
  "junio",
  "julio",
  "agosto",
  "septiembre",
  "octubre",
  "noviembre",
  "diciembre",
];

function formatearFecha(valor) {
  if (!valor) return "";

  const formatearPartes = (dia, mes, anio) =>
    `${String(dia).padStart(2, "0")}/${String(mes).padStart(2, "0")}/${anio}`;

  if (valor instanceof Date && !Number.isNaN(valor.getTime())) {
    return formatearPartes(
      valor.getDate(),
      valor.getMonth() + 1,
      valor.getFullYear(),
    );
  }

  const texto = String(valor).trim();
  const iso = texto.match(/^(\d{4})-(\d{1,2})-(\d{1,2})/);
  if (iso) return formatearPartes(iso[3], iso[2], iso[1]);

  const numerica = texto.match(/^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$/);
  if (numerica) return formatearPartes(numerica[1], numerica[2], numerica[3]);

  const larga = texto.match(/^(\d{1,2})\s+de\s+([a-záéíóúñ]+)\s+de\s+(\d{4})$/i);
  if (larga) {
    const mes = MESES.indexOf(larga[2].toLocaleLowerCase("es")) + 1;
    if (mes) return formatearPartes(larga[1], mes, larga[3]);
  }

  return texto;
}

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
  const nombreFinalizador = resultado.finalizado_por_nombre ?? "";
  const cargoFinalizador = aMayusculas(resultado.finalizado_por_cargo ?? "—");
  const ahora = new Date();
  const generadoEn = `${formatearFecha(ahora)} ${ahora.toLocaleTimeString("es-BO")}`;
  const titulo = tipo === "citologia" ? "Examen citopatológico" : "Examen anatomopatológico";

  const filasIdentidad = tipo === "biopsia"
    ? `<div class="identity-grid">
        ${filaCampo("Paciente", aMayusculas(nombre), "patient-name")}
        ${filaCampo("Sexo", sexo)}
        ${filaCampo("Edad", edad)}
        ${filaCampo("Médico solicitante", aMayusculas(solicitante), "wide")}
        ${filaCampo("Fecha de recepción", formatearFecha(fechaRecepcion), "wide")}
        ${filaCampo("Procedencia", aMayusculas(procedencia), "wide")}
        ${filaCampo("Fecha de informe", formatearFecha(fechaInforme), "wide")}
      </div>`
    : `<div class="identity-grid">
        ${filaCampo("Paciente", aMayusculas(nombre), "patient-name")}
        ${filaCampo("Sexo", sexo)}
        ${filaCampo("Edad", edad)}
        ${filaCampo("Médico solicitante", aMayusculas(solicitante), "wide")}
        ${filaCampo("Fecha de recepción", formatearFecha(fechaRecepcion), "wide")}
        ${filaCampo("Procedencia", aMayusculas(procedencia), "wide")}
        ${filaCampo("Fecha de informe", formatearFecha(fechaInforme), "wide")}
        ${filaCampo("Muestra", resultado.resultadoMuestra === "Satisfactorio" ? "Satisfactoria" : resultado.resultadoMuestra === "Insatisfactorio" ? "Insatisfactoria" : resultado.resultadoMuestra ?? "", "wide")}
      </div>`;

  const cuerpoInforme = tipo === "biopsia"
    ? `<div class="section-heading">Datos del estudio</div>
       ${filaCampo("Material (naturaleza de la muestra)", aMayusculas(material), "wide")}
       <div class="clinical-fields">
         ${filaNarrativa("Diagnóstico clínico", resultado.diagnostico_clinico)}
         ${filaNarrativa("Examen macroscópico", resultado.examen_macroscopico)}
         ${filaNarrativa("Examen microscópico", resultado.examen_microscopico)}
         ${filaNarrativa("Diagnóstico", resultado.diagnostico, true)}
        ${resultado.sugerencias?.trim() ? filaNarrativa("Notas", resultado.sugerencias) : ""}
       </div>`
    : `<div class="section-heading">Evaluación citológica</div>
        ${filaNarrativa("Causa de muestra insatisfactoria", resultado.causaInsatisfactorio ?? resultado.causa_insatisfactorio ?? "")}
       ${filaNarrativa("Datos clínicos", resultado.datosClinicosValue ?? resultado.diagnostico_clinico)}
       <section class="bethesda-section">
         <h2>Clasificación Bethesda</h2>
         ${marcadoBethesda(resultado)}
       </section>
        ${filaNarrativa("Flora microbiana", aMayusculas(etiquetaFlora(resultado)))}
       ${filaNarrativa("Resultado", resultado.diagnostico, true)}
       ${filaNarrativa("Sugerencia", resultado.sugerencias ?? resultado.sugerencia)}`;

  return `<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escaparHTML(titulo)} — ${escaparHTML(codigo)}</title>
<style>
  @page { size: letter portrait; margin: 0; }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; }
  body { color: #252a2d; font-family: Georgia, "Times New Roman", serif; font-size: 11pt; line-height: 1.42; }
  .report { width: 8.5in; max-width: 8.5in; min-height: 11in; margin: 0 auto; padding: 0.35in 0.4in; border: 0; }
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
  .field-row { min-width: 0; display: flex; justify-content: flex-start; align-items: baseline; gap: .35em; padding: 2px 0; border-bottom: 1px dotted #c8c3be; font: 11px/1.35 Arial, sans-serif; }
  .field-row.wide { grid-column: 1 / -1; }
  .field-label { flex: 0 0 auto; color: #636369; font: 600 11px/1.35 Arial, sans-serif; letter-spacing: .08em; text-transform: uppercase; }
  .field-label::after { content: ":"; }
  .field-value { min-width: 0; text-align: left; font-weight: 500; overflow-wrap: anywhere; }
  .section-heading { margin: 13px 0 6px; padding-bottom: 4px; border-bottom: 1px solid #7a2035; color: #7a2035; font-size: 9pt; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
  .clinical-fields { display: flex; flex-direction: column; min-height: 4.35in; margin-top: 10px; border: 1px solid #c8c3be; }
  .clinical-fields .narrative { flex: 1 0 0; }
  .narrative { min-height: .68in; padding: 10px 10px 13px; border-bottom: 1px solid #d8d4cf; break-inside: auto; }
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
  .signature-footer { display: flex; justify-content: space-between; align-items: flex-end; gap: 20px; margin-top: 2cm; break-inside: avoid; }
  .signature { min-width: 190px; text-align: center; color: #41494d; font-size: 9pt; }
  .signature-line { margin-bottom: 5px; border-top: 1px solid #252a2d; }
  .signature-cargo { display: block; font-weight: 700; }
  .signature small { font-size: 8pt; }
  .generated-meta { color: #636369; text-align: left; font: 8px/1.4 Arial, sans-serif; }
  @media screen {
    body { padding: 20px; background: #f0efed; }
    .report { background: #fff; box-shadow: 0 3px 16px rgba(40, 35, 32, .12); }
  }
  @media print {
    html, body { width: 8.5in; min-height: 11in; }
    body { margin: 0; padding: 0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    .report { width: 8.5in; max-width: none; min-height: 11in; height: auto; margin: 0; box-shadow: none; }
    .field-row, .bethesda-option { break-inside: avoid; }
    .clinical-fields, .bethesda-section { overflow: visible; }
  }
  @media screen and (max-width: 600px) {
    .report { width: 100%; max-width: none; min-height: 0; padding: 18px; }
    .header { align-items: flex-start; }
    .institution h1 { font-size: 12pt; }
    .code-value { font-size: 16pt; }
    .identity-grid { grid-template-columns: 1fr 1fr; }
    .field-row.wide { grid-column: 1 / -1; }
    .signature-footer { flex-direction: column-reverse; align-items: stretch; }
    .generated-meta { order: 2; }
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
      <div class="generated-meta">
        Generado: ${escaparHTML(generadoEn)}<br>
        Sistema de Anatomía Patológica USFX
      </div>
      <div class="signature">
        <div class="signature-line"></div>
        <strong>${escaparHTML(valorOTraza(nombreFinalizador))}</strong><br>
        <span class="signature-cargo">${escaparHTML(cargoFinalizador)}</span>
        <small>${escaparHTML(INSTITUTO)}<br>U.M.R.P.S.F.X.CH.</small>
      </div>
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
