import React, { useEffect, useMemo, useRef, useState } from "react";
import { apiClient, formatApiError } from "@/lib/api";
import { construirFilasPDF } from "@/lib/reportPdfRows";
import { construirFilasHojaCalculo, construirFilasTablaReporte } from "@/lib/reportRows";
import { construirSeccionesReporte, resumirSeccionesReporte } from "@/lib/reportSections";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent } from "@/components/ui/card";
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select";
import { toast } from "sonner";
import jsPDF from "jspdf";
import autoTable from "jspdf-autotable";
import * as XLSX from "xlsx";
import {
    Activity,
    CalendarDays,
    ChevronLeft,
    ChevronRight,
    ClipboardCheck,
    Download,
    FileSpreadsheet,
    FileText,
    Filter,
    Microscope,
    RotateCcw,
    Search,
} from "lucide-react";

const TAMANO_PAGINA = 100;
const PERIODOS = [
    { value: "diario", label: "Diario" },
    { value: "semanal", label: "Semanal" },
    { value: "mensual", label: "Mensual" },
    { value: "rango", label: "Rango de fechas" },
];
const fechaLocal = (fechaBase) => {
    const anio = fechaBase.getFullYear();
    const mes = String(fechaBase.getMonth() + 1).padStart(2, "0");
    const dia = String(fechaBase.getDate()).padStart(2, "0");
    return `${anio}-${mes}-${dia}`;
};
const hoy = fechaLocal(new Date());
const formatoFecha = (valor) => {
    if (!valor) return "—";
    const fechaObjeto = new Date(`${String(valor).slice(0, 10)}T12:00:00`);
    return Number.isNaN(fechaObjeto.getTime())
        ? valor
        : new Intl.DateTimeFormat("es-BO", { day: "2-digit", month: "2-digit", year: "numeric" }).format(fechaObjeto);
};
const formatoMonto = (valor) => new Intl.NumberFormat("es-BO", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
}).format(Number(valor) || 0);

function obtenerRango(periodo, fecha, desde, hasta) {
    if (periodo === "rango") return { desde, hasta };
    const base = new Date(`${fecha || hoy}T12:00:00`);
    if (periodo === "diario") return { desde: fecha || hoy, hasta: fecha || hoy };
    if (periodo === "semanal") {
        const lunes = new Date(base);
        lunes.setDate(base.getDate() - ((base.getDay() + 6) % 7));
        const domingo = new Date(lunes);
        domingo.setDate(lunes.getDate() + 6);
        return { desde: fechaLocal(lunes), hasta: fechaLocal(domingo) };
    }
    const primero = new Date(base.getFullYear(), base.getMonth(), 1, 12);
    const ultimo = new Date(base.getFullYear(), base.getMonth() + 1, 0, 12);
    return { desde: fechaLocal(primero), hasta: fechaLocal(ultimo) };
}

function Indicador({ etiqueta, valor, detalle, icono: Icono, tono = "vino" }) {
    const colorAcento = tono === "salvia" ? "#698779" : tono === "azul" ? "#243747" : "#7d2d3b";
    return (
        <Card className="rounded-sm border-[#e2dfd8] bg-[#fffefa] shadow-none">
            <CardContent className="flex items-start justify-between p-5">
                <div>
                    <div className="text-[10px] font-semibold uppercase tracking-[0.17em] text-[#858986]">{etiqueta}</div>
                    <div className="mt-2 font-serif-display text-3xl leading-none text-[#243747]">{valor}</div>
                    <div className="mt-2 text-xs text-[#777c7b]">{detalle}</div>
                </div>
                <div className="flex h-10 w-10 items-center justify-center border border-[#e8e5de]" style={{ color: colorAcento, background: `${colorAcento}0c` }}>
                    <Icono size={18} strokeWidth={1.7} />
                </div>
            </CardContent>
        </Card>
    );
}

export default function PaginaReportes() {
    const [periodo, setPeriodo] = useState("diario");
    const [fecha, setFecha] = useState(hoy);
    const [desde, setDesde] = useState(hoy);
    const [hasta, setHasta] = useState(hoy);
    const [centroId, setCentroId] = useState("todos");
    const [tipo, setTipo] = useState("todos");
    const [registradorId, setRegistradorId] = useState("todos");
    const [centros, setCentros] = useState([]);
    const [registradores, setRegistradores] = useState([]);
    const [datos, setDatos] = useState(null);
    const [cargando, setCargando] = useState(false);
    const [cargandoCatalogos, setCargandoCatalogos] = useState(true);
    const [error, setError] = useState("");
    const [pagina, setPagina] = useState(1);
    const identificadorSolicitud = useRef(0);

    useEffect(() => {
        let activo = true;
        Promise.all([
            apiClient.get("/centros-salud", { params: { pag: 1, tam: 100 } }),
            apiClient.get("/reportes/registradores"),
        ]).then(([respuestaCentros, respuestaRegistradores]) => {
            if (!activo) return;
            const datosCentros = respuestaCentros.data;
            const listaCentros = Array.isArray(datosCentros) ? datosCentros : datosCentros?.items || [];
            setCentros(listaCentros);
            setRegistradores(Array.isArray(respuestaRegistradores.data) ? respuestaRegistradores.data : []);
        }).catch((errorSolicitud) => {
            if (activo) toast.error(formatApiError(errorSolicitud));
        }).finally(() => {
            if (activo) setCargandoCatalogos(false);
        });
        return () => { activo = false; };
    }, []);

    const estudios = useMemo(() => construirFilasTablaReporte(datos || {}), [datos]);
    const secciones = useMemo(() => construirSeccionesReporte(datos || {}), [datos]);
    const resumen = useMemo(() => resumirSeccionesReporte(secciones, datos?.totales), [secciones, datos]);
    const paginas = Math.max(1, Math.ceil(estudios.length / TAMANO_PAGINA));
    const filasVisibles = useMemo(
        () => estudios.slice((pagina - 1) * TAMANO_PAGINA, pagina * TAMANO_PAGINA),
        [estudios, pagina],
    );

    const generarReporte = async () => {
        if (periodo === "rango" && (!desde || !hasta || desde > hasta)) {
            setError("Indique un rango válido: la fecha inicial debe ser anterior o igual a la fecha final.");
            return;
        }
        const solicitud = ++identificadorSolicitud.current;
        setCargando(true);
        setError("");
        setPagina(1);
        try {
            const rango = obtenerRango(periodo, fecha, desde, hasta);
            const params = { periodo, ...rango };
            if (centroId !== "todos") params.centro_salud_id = centroId;
            if (tipo !== "todos") params.tipo_estudio = tipo;
            if (registradorId !== "todos") params.registrador_id = registradorId;
            const respuesta = await apiClient.get("/reportes", { params });
            if (solicitud === identificadorSolicitud.current) setDatos(respuesta.data);
        } catch (errorSolicitud) {
            if (solicitud === identificadorSolicitud.current) {
                setError(formatApiError(errorSolicitud));
                setDatos(null);
            }
        } finally {
            if (solicitud === identificadorSolicitud.current) setCargando(false);
        }
    };

    const exportarPDF = () => {
        if (!datos) return;
        const documento = new jsPDF({ orientation: "landscape", unit: "pt", format: "a3" });
        const ancho = documento.internal.pageSize.getWidth();
        documento.setFont("times", "bold");
        documento.setFontSize(16);
        documento.setTextColor(36, 55, 71);
        documento.text("Servicio de Anatomía Patológica · Reporte de estudios", 38, 36);
        documento.setFont("times", "normal");
        documento.setFontSize(9);
        documento.setTextColor(105, 112, 111);
        documento.text(`Periodo: ${formatoFecha(datos.desde)} — ${formatoFecha(datos.hasta)}   ·   Centro: ${datos.centro_salud_nombre || "Todos los centros"}`, 38, 53);
        documento.text(`Registros: ${estudios.length}   ·   Cantidad: ${resumen.cantidad}   ·   Monto total: Bs. ${formatoMonto(resumen.monto)}`, ancho - 38, 53, { align: "right" });
        autoTable(documento, {
            startY: 68,
            head: [["Código", "Tipo", "Recepción", "Paciente", "Muestra", "Centro de salud", "Cód. factura", "Cant.", "Precio unit.", "Total", "ID registrador", "Registrador", "Resultado"]],
            body: construirFilasPDF(estudios),
            margin: { left: 38, right: 38 },
            styles: { font: "helvetica", fontSize: 7, cellPadding: 4, overflow: "linebreak", textColor: [40, 51, 59] },
            headStyles: { fillColor: [125, 45, 59], textColor: [255, 255, 255], fontStyle: "bold" },
            alternateRowStyles: { fillColor: [248, 246, 241] },
            columnStyles: { 7: { halign: "right" }, 8: { halign: "right" }, 9: { halign: "right" } },
        });
        documento.save(`reporte-patologia-${datos.desde || hoy}-${datos.hasta || hoy}.pdf`);
    };

    const exportarXLSX = () => {
        if (!datos) return;
        const { encabezados, filas } = construirFilasHojaCalculo(estudios);
        const hoja = XLSX.utils.aoa_to_sheet([
            ["Reporte de estudios · Servicio de Anatomía Patológica"],
            ["Periodo", formatoFecha(datos.desde), "Hasta", formatoFecha(datos.hasta)],
            ["Centro de salud", datos.centro_salud_nombre || "Todos los centros"],
            ["Total de estudios", resumen.conteo, "Cantidad", resumen.cantidad, "Monto total (Bs.)", resumen.monto],
            [],
            encabezados,
            ...filas,
        ]);
        hoja["!cols"] = [16, 18, 18, 25, 24, 24, 24, 12, 16, 16, 16, 24, 20].map((wch) => ({ wch }));
        const libro = XLSX.utils.book_new();
        XLSX.utils.book_append_sheet(libro, hoja, "Estudios");
        XLSX.writeFile(libro, `reporte-patologia-${datos.desde || hoy}-${datos.hasta || hoy}.xlsx`);
    };

    const cambiarPeriodo = (valor) => {
        setPeriodo(valor);
        setDatos(null);
        setError("");
    };

    return (
        <div className="space-y-6 pb-8" data-testid="reportes-patologia-page">
            <section className="relative overflow-hidden border border-[#e2dfd8] bg-[#fffefa] px-5 py-6 sm:px-8 sm:py-8">
                <div className="absolute right-0 top-0 h-full w-1.5 bg-[#7d2d3b]" />
                <div className="flex flex-col justify-between gap-5 md:flex-row md:items-end">
                    <div>
                        <div className="mb-2 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.2em] text-[#7d2d3b]">
                            <Microscope size={14} /> Registro y trazabilidad
                        </div>
                        <h1 className="font-serif-display text-3xl text-[#243747] sm:text-[2.6rem]">Reporte de Patología</h1>
                        <p className="mt-2 max-w-2xl text-sm leading-6 text-[#697276]">
                            Consulte biopsias y citologías por periodo, centro y responsable del resultado.
                        </p>
                    </div>
                    {datos && (
                        <div className="flex flex-wrap gap-2">
                            <Button variant="outline" onClick={exportarPDF} className="h-10 rounded-sm border-[#d8d3ca] bg-transparent text-[#243747] hover:bg-[#f5f2ec]" data-testid="exportar-pdf">
                                <FileText size={15} className="mr-2" /> Exportar PDF
                            </Button>
                            <Button variant="outline" onClick={exportarXLSX} className="h-10 rounded-sm border-[#d8d3ca] bg-transparent text-[#243747] hover:bg-[#f5f2ec]" data-testid="exportar-xlsx">
                                <FileSpreadsheet size={15} className="mr-2" /> Exportar XLSX
                            </Button>
                        </div>
                    )}
                </div>
            </section>

            <Card className="rounded-sm border-[#e2dfd8] bg-[#fffefa] shadow-none">
                <CardContent className="p-5 sm:p-6">
                    <div className="mb-5 flex items-center gap-2">
                        <div className="flex h-8 w-8 items-center justify-center bg-[#f4e9e8] text-[#7d2d3b]">
                            <Filter size={15} />
                        </div>
                        <div>
                            <h2 className="text-sm font-semibold text-[#28333b]">Criterios de consulta</h2>
                            <p className="text-xs text-[#858986]">Los filtros se aplican en el servidor.</p>
                        </div>
                    </div>
                    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
                        <div className="space-y-1.5">
                            <Label className="text-xs font-semibold text-[#606b70]">Periodo</Label>
                            <Select value={periodo} onValueChange={cambiarPeriodo}>
                                <SelectTrigger className="h-10 rounded-sm border-[#d8d3ca] bg-[#fffefa]"><SelectValue /></SelectTrigger>
                                <SelectContent>{PERIODOS.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}</SelectContent>
                            </Select>
                        </div>
                        {periodo === "rango" ? (
                            <>
                                <div className="space-y-1.5">
                                    <Label htmlFor="fecha-desde" className="text-xs font-semibold text-[#606b70]">Desde</Label>
                                    <Input id="fecha-desde" type="date" value={desde} onChange={(event) => setDesde(event.target.value)} className="h-10 rounded-sm border-[#d8d3ca]" />
                                </div>
                                <div className="space-y-1.5">
                                    <Label htmlFor="fecha-hasta" className="text-xs font-semibold text-[#606b70]">Hasta</Label>
                                    <Input id="fecha-hasta" type="date" value={hasta} onChange={(event) => setHasta(event.target.value)} className="h-10 rounded-sm border-[#d8d3ca]" />
                                </div>
                            </>
                        ) : (
                            <div className="space-y-1.5">
                                <Label htmlFor="fecha-periodo" className="text-xs font-semibold text-[#606b70]">{periodo === "diario" ? "Fecha" : "Fecha de referencia"}</Label>
                                <div className="relative">
                                    <CalendarDays size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[#858986]" />
                                    <Input id="fecha-periodo" type="date" value={fecha} onChange={(event) => setFecha(event.target.value)} className="h-10 rounded-sm border-[#d8d3ca] pl-9" />
                                </div>
                            </div>
                        )}
                        <div className="space-y-1.5">
                            <Label className="text-xs font-semibold text-[#606b70]">Centro de salud</Label>
                            <Select value={centroId} onValueChange={setCentroId}>
                                <SelectTrigger className="h-10 rounded-sm border-[#d8d3ca] bg-[#fffefa]"><SelectValue placeholder="Todos los centros" /></SelectTrigger>
                                <SelectContent>
                                    <SelectItem value="todos">Todos los centros</SelectItem>
                                    {centros.map((centro) => <SelectItem key={centro.id ?? centro.codigo} value={String(centro.id ?? centro.codigo)}>{centro.nombre}</SelectItem>)}
                                </SelectContent>
                            </Select>
                        </div>
                        <div className="space-y-1.5">
                            <Label className="text-xs font-semibold text-[#606b70]">Tipo de estudio</Label>
                            <Select value={tipo} onValueChange={setTipo}>
                                <SelectTrigger className="h-10 rounded-sm border-[#d8d3ca] bg-[#fffefa]"><SelectValue /></SelectTrigger>
                                <SelectContent>
                                    <SelectItem value="todos">Todos los tipos</SelectItem>
                                    <SelectItem value="Biopsia">Biopsia</SelectItem>
                                    <SelectItem value="Citologia">Citología</SelectItem>
                                </SelectContent>
                            </Select>
                        </div>
                        <div className="space-y-1.5">
                            <Label className="text-xs font-semibold text-[#606b70]">Registrador del resultado</Label>
                            <Select value={registradorId} onValueChange={setRegistradorId}>
                                <SelectTrigger className="h-10 rounded-sm border-[#d8d3ca] bg-[#fffefa]"><SelectValue placeholder="Todos los registradores" /></SelectTrigger>
                                <SelectContent>
                                    <SelectItem value="todos">Todos los registradores</SelectItem>
                                    {registradores.map((registrador) => <SelectItem key={registrador.id} value={String(registrador.id)}>{registrador.nombre} · {registrador.rol}</SelectItem>)}
                                </SelectContent>
                            </Select>
                        </div>
                    </div>
                    {cargandoCatalogos && <p className="mt-3 text-xs text-[#858986]">Cargando centros y registradores…</p>}
                    <div className="mt-5 flex flex-col gap-3 border-t border-[#eeeae3] pt-4 sm:flex-row sm:items-center">
                        <Button onClick={generarReporte} disabled={cargando} className="h-10 rounded-sm bg-[#7d2d3b] px-5 text-white hover:bg-[#682330]" data-testid="generar-reporte">
                            {cargando ? <Activity size={15} className="mr-2 animate-pulse" /> : <Search size={15} className="mr-2" />}
                            {cargando ? "Consultando…" : "Generar reporte"}
                        </Button>
                        <p className="text-xs text-[#858986]">El registrador corresponde a quien guardó el resultado del estudio.</p>
                    </div>
                </CardContent>
            </Card>

            {error && (
                <div role="alert" className="flex flex-col gap-3 border border-[#e8c7c7] bg-[#fff7f6] p-4 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                        <div className="text-sm font-semibold text-[#7d2d3b]">No fue posible generar el reporte</div>
                        <p className="mt-1 text-sm text-[#6e5657]">{error}</p>
                    </div>
                    <Button variant="outline" onClick={generarReporte} disabled={cargando} className="shrink-0 rounded-sm border-[#d8b7b8] text-[#7d2d3b]">
                        <RotateCcw size={14} className="mr-2" /> Reintentar
                    </Button>
                </div>
            )}

            {cargando && (
                <div className="space-y-4" aria-label="Cargando reporte">
                    <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                        {[1, 2, 3].map((item) => <div key={item} className="h-28 animate-pulse border border-[#e2dfd8] bg-[#eeece6]" />)}
                    </div>
                    <div className="h-52 animate-pulse border border-[#e2dfd8] bg-[#eeece6]" />
                </div>
            )}

            {datos && !cargando && (
                <>
                    <section className="grid grid-cols-1 gap-3 sm:grid-cols-3" aria-label="Resumen del reporte">
                        <Indicador etiqueta="Estudios registrados" valor={resumen.conteo.toLocaleString("es-BO")} detalle={`${resumen.biopsias.conteo} biopsias · ${resumen.citologias.conteo} citologías`} icono={ClipboardCheck} />
                        <Indicador etiqueta="Cantidad procesada" valor={resumen.cantidad.toLocaleString("es-BO")} detalle={`Biopsias ${resumen.biopsias.cantidad} · Citologías ${resumen.citologias.cantidad}`} icono={Microscope} tono="salvia" />
                        <Indicador etiqueta="Monto total" valor={`Bs. ${formatoMonto(resumen.monto)}`} detalle="Suma del resultado filtrado" icono={Activity} tono="azul" />
                    </section>
                    <section className="overflow-hidden border border-[#e2dfd8] bg-[#fffefa]">
                        <div className="flex flex-col gap-3 border-b border-[#e8e5de] px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
                            <div>
                                <h2 className="font-serif-display text-xl text-[#243747]">Estudios encontrados</h2>
                                <p className="mt-1 text-xs text-[#777c7b]">
                                    {formatoFecha(datos.desde)} — {formatoFecha(datos.hasta)}
                                    {datos.centro_salud_nombre ? ` · ${datos.centro_salud_nombre}` : " · Todos los centros"}
                                </p>
                            </div>
                            <div className="text-xs text-[#777c7b]">
                                {estudios.length.toLocaleString("es-BO")} registros · Exportación completa
                            </div>
                        </div>
                        {estudios.length === 0 ? (
                            <div className="flex flex-col items-center px-6 py-14 text-center">
                                <div className="mb-4 flex h-12 w-12 items-center justify-center bg-[#f4e9e8] text-[#7d2d3b]"><Search size={20} /></div>
                                <h3 className="font-serif-display text-xl text-[#243747]">Sin estudios para estos filtros</h3>
                                <p className="mt-2 max-w-md text-sm text-[#777c7b]">Pruebe con otro periodo o retire alguno de los criterios de consulta.</p>
                            </div>
                        ) : (
                            <>
                                <div className="max-h-[64vh] overflow-auto">
                                    <table className="w-full min-w-[1600px] border-collapse text-left text-xs">
                                        <thead className="sticky top-0 z-10 bg-[#f3f0e9] text-[10px] uppercase tracking-[0.08em] text-[#606b70]">
                                            <tr>
                                                {["Código", "Tipo", "Fecha recepción", "Paciente", "Muestra", "Centro de salud", "Cód. factura centro", "Cantidad", "Precio unitario", "Total", "Registrador ID", "Registrador", "Resultado"].map((heading) => <th key={heading} className="whitespace-nowrap border-b border-[#e2dfd8] px-3 py-3 font-semibold">{heading}</th>)}
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {filasVisibles.map((estudio, index) => (
                                                <tr key={`${estudio.codigo}-${index}`} className="border-b border-[#eeece6] text-[#3d494e] transition-colors hover:bg-[#faf8f3]">
                                                    <td className="whitespace-nowrap px-3 py-3 font-semibold text-[#243747]">{estudio.codigo || "—"}</td>
                                                    <td className="whitespace-nowrap px-3 py-3"><span className={`inline-flex border px-2 py-1 text-[10px] font-semibold ${estudio.tipo_estudio === "Biopsia" ? "border-[#e6d2cb] bg-[#f7eeeb] text-[#7d2d3b]" : "border-[#d4e0d7] bg-[#eff5f0] text-[#52715f]"}`}>{estudio.tipo_estudio || "—"}</span></td>
                                                    <td className="whitespace-nowrap px-3 py-3 tabular-nums">{formatoFecha(estudio.fecha_recepcion)}</td>
                                                    <td className="max-w-[180px] truncate px-3 py-3" title={estudio.paciente}>{estudio.paciente || "—"}</td>
                                                    <td className="max-w-[180px] truncate px-3 py-3" title={estudio.muestra}>{estudio.muestra || "—"}</td>
                                                    <td className="max-w-[180px] truncate px-3 py-3" title={estudio.centro_salud}>{estudio.centro_salud || "—"}</td>
                                                    <td className="whitespace-nowrap px-3 py-3">{estudio.cod_factura_centro || "—"}</td>
                                                    <td className="px-3 py-3 text-right tabular-nums">{Number(estudio.cantidad) || 0}</td>
                                                    <td className="whitespace-nowrap px-3 py-3 text-right tabular-nums">{formatoMonto(estudio.precio_unitario)}</td>
                                                    <td className="whitespace-nowrap px-3 py-3 text-right font-semibold tabular-nums">{formatoMonto(estudio.total)}</td>
                                                    <td className="px-3 py-3 tabular-nums">{estudio.registrador_id || "—"}</td>
                                                    <td className="max-w-[180px] truncate px-3 py-3" title={estudio.registrador_nombre}>{estudio.registrador_nombre || "—"}</td>
                                                    <td className="whitespace-nowrap px-3 py-3">
                                                        <span className={`inline-flex items-center gap-1.5 ${estudio.resultado_finalizado ? "text-[#52715f]" : "text-[#777c7b]"}`}>
                                                            <span className={`h-1.5 w-1.5 rounded-full ${estudio.resultado_finalizado ? "bg-[#698779]" : "bg-[#b6b6ad]"}`} />
                                                            {estudio.resultado_finalizado ? "Finalizado" : "Pendiente"}
                                                        </span>
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                                <footer className="flex flex-col gap-3 border-t border-[#e8e5de] px-5 py-3 sm:flex-row sm:items-center sm:justify-between">
                                    <div className="text-xs text-[#777c7b]">
                                        Mostrando {((pagina - 1) * TAMANO_PAGINA) + 1}–{Math.min(pagina * TAMANO_PAGINA, estudios.length)} de {estudios.length.toLocaleString("es-BO")} registros
                                    </div>
                                    <div className="flex items-center gap-2">
                                        <Button variant="outline" size="sm" onClick={() => setPagina((actual) => Math.max(1, actual - 1))} disabled={pagina <= 1} className="h-8 rounded-sm border-[#d8d3ca] px-2" aria-label="Página anterior">
                                            <ChevronLeft size={15} />
                                        </Button>
                                        <span className="min-w-[90px] text-center text-xs tabular-nums text-[#606b70]">Página {pagina} de {paginas}</span>
                                        <Button variant="outline" size="sm" onClick={() => setPagina((actual) => Math.min(paginas, actual + 1))} disabled={pagina >= paginas} className="h-8 rounded-sm border-[#d8d3ca] px-2" aria-label="Página siguiente">
                                            <ChevronRight size={15} />
                                        </Button>
                                    </div>
                                </footer>
                            </>
                        )}
                    </section>
                </>
            )}

            {!datos && !cargando && !error && (
                <div className="border border-dashed border-[#d8d3ca] bg-[#f8f6f1] px-6 py-10 text-center">
                    <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center border border-[#e2dfd8] bg-[#fffefa] text-[#7d2d3b]"><Download size={18} /></div>
                    <h2 className="font-serif-display text-xl text-[#243747]">Prepare una consulta</h2>
                    <p className="mx-auto mt-2 max-w-lg text-sm text-[#777c7b]">Seleccione los criterios y genere el reporte para revisar el detalle trazable de biopsias y citologías.</p>
                </div>
            )}
        </div>
    );
}
