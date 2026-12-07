const numero = (valor) => {
    const resultado = Number(valor);
    return Number.isFinite(resultado) ? resultado : 0;
};

export function construirSeccionesReporte(reporte = {}) {
    const registros = [
        ...(Array.isArray(reporte.estudios) ? reporte.estudios : []),
    ];
    const origenRegistros = registros.length
        ? registros
        : [...(reporte.citologias || []), ...(reporte.biopsias || [])];
    const grupos = ["Biopsia", "Citologia"].map((tipo) => {
        const estudios = origenRegistros.filter((item) => item.tipo_estudio === tipo);
        return {
            key: tipo.toLocaleLowerCase("es"),
            tipo,
            estudios,
            conteo: estudios.length,
            cantidad: estudios.reduce((suma, item) => suma + numero(item.cantidad), 0),
            monto: estudios.reduce((suma, item) => suma + numero(item.total), 0),
        };
    });
    return grupos;
}

export function resumirSeccionesReporte(secciones = [], totales = {}) {
    return {
        conteo: numero(totales.estudios) || secciones.reduce((suma, grupo) => suma + grupo.conteo, 0),
        cantidad: numero(totales.cantidad) || secciones.reduce((suma, grupo) => suma + grupo.cantidad, 0),
        monto: numero(totales.monto) || secciones.reduce((suma, grupo) => suma + grupo.monto, 0),
        biopsias: secciones.find((grupo) => grupo.tipo === "Biopsia") || { conteo: 0, cantidad: 0, monto: 0 },
        citologias: secciones.find((grupo) => grupo.tipo === "Citologia") || { conteo: 0, cantidad: 0, monto: 0 },
    };
}
