const numero = (valor) => {
    const resultado = Number(valor);
    return Number.isFinite(resultado) ? resultado : 0;
};

const formatoFecha = (valor) => {
    if (!valor) return "—";
    const fechaLocal = new Date(`${String(valor).slice(0, 10)}T12:00:00`);
    return Number.isNaN(fechaLocal.getTime())
        ? String(valor)
        : new Intl.DateTimeFormat("es-BO", { day: "2-digit", month: "2-digit", year: "numeric" }).format(fechaLocal);
};

export function construirFilasPDF(estudios = []) {
    return estudios.map((estudio) => [
        estudio.codigo || "—",
        estudio.tipo_estudio || "—",
        formatoFecha(estudio.fecha_recepcion),
        estudio.paciente || "—",
        estudio.muestra || "—",
        estudio.centro_salud || "—",
        estudio.cod_factura_centro || "—",
        numero(estudio.cantidad),
        numero(estudio.precio_unitario).toFixed(2),
        numero(estudio.total).toFixed(2),
        estudio.registrador_id ?? "—",
        estudio.registrador_nombre || "—",
        estudio.resultado_finalizado ? "Finalizado" : "Pendiente",
    ]);
}
