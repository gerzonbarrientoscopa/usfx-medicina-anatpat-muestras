const CAMPOS_ESTUDIO = [
    "codigo",
    "tipo_estudio",
    "fecha_recepcion",
    "paciente",
    "muestra",
    "centro_salud",
    "cod_factura_centro",
    "cantidad",
    "precio_unitario",
    "total",
    "registrador_id",
    "registrador_nombre",
    "resultado_finalizado",
];

const numero = (valor) => {
    const resultado = Number(valor);
    return Number.isFinite(resultado) ? resultado : 0;
};

export function construirFilasTablaReporte(reporte = {}) {
    const estudios = Array.isArray(reporte.estudios) && reporte.estudios.length
        ? reporte.estudios
        : [...(reporte.citologias || []), ...(reporte.biopsias || [])];

    return estudios.map((estudio) => Object.fromEntries(
        CAMPOS_ESTUDIO.map((campo) => [campo, estudio?.[campo] ?? ""]),
    ));
}

export function construirFilasHojaCalculo(estudios = []) {
    const encabezados = [
        "Código",
        "Tipo de estudio",
        "Fecha de recepción",
        "Paciente",
        "Muestra",
        "Centro de salud",
        "Código de factura del centro",
        "Cantidad",
        "Precio unitario",
        "Total",
        "ID registrador",
        "Registrador",
        "Resultado finalizado",
    ];
    const filas = estudios.map((estudio) => [
        estudio.codigo,
        estudio.tipo_estudio,
        estudio.fecha_recepcion,
        estudio.paciente,
        estudio.muestra,
        estudio.centro_salud,
        estudio.cod_factura_centro,
        numero(estudio.cantidad),
        numero(estudio.precio_unitario),
        numero(estudio.total),
        estudio.registrador_id,
        estudio.registrador_nombre,
        estudio.resultado_finalizado ? "Sí" : "No",
    ]);
    return { encabezados, filas };
}

export { CAMPOS_ESTUDIO };
