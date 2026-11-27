import React, { useEffect, useState } from 'react';
import { apiClient } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { toast } from 'sonner';
import { Printer, FileBarChart } from 'lucide-react';

const MESES = ['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre'];

export const ReporteSeguros = () => {
  const [filtro, setFiltro] = useState('hoy');
  const [fecha, setFecha] = useState(new Date().toISOString().split('T')[0]);
  const [mes, setMes] = useState((new Date().getMonth() + 1).toString());
  const [anio, setAnio] = useState(new Date().getFullYear().toString());
  const [fechaInicio, setFechaInicio] = useState('');
  const [fechaFin, setFechaFin] = useState('');
  const [centroSalud, setCentroSalud] = useState('');
  const [centrosSalud, setCentrosSalud] = useState([]);
  const [reporte, setReporte] = useState(null);

  useEffect(() => {
    fetchCentrosSalud();
  }, []);

  const fetchCentrosSalud = async () => {
    try {
      const response = await apiClient.get('/centros-salud?tam=100');
      setCentrosSalud(response.data);
    } catch (error) {
      toast.error('Error al cargar centros de salud');
    }
  };

  const handleGenerarReporte = async () => {
    if (!centroSalud) {
      toast.error('Seleccione un centro de salud');
      return;
    }

    let params = `filtro=${filtro}&centro_salud_codigo=${centroSalud}`;
    if (filtro === 'dia') params += `&fecha=${fecha}`;
    else if (filtro === 'mes') params += `&mes=${mes}&anio=${anio}`;
    else if (filtro === 'rango') {
      if (!fechaInicio || !fechaFin) { toast.error('Seleccione ambas fechas'); return; }
      params += `&fecha_inicio=${fechaInicio}&fecha_fin=${fechaFin}`;
    }

    try {
      const response = await apiClient.get(`/reportes/estadistica?${params}`);
      setReporte(response.data);
      toast.success('Reporte generado');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error al generar reporte');
    }
  };

  const getDescripcionFiltro = () => {
    if (filtro === 'hoy') {
      const hoy = new Date();
      return `${hoy.getDate().toString().padStart(2, '0')}/${(hoy.getMonth() + 1).toString().padStart(2, '0')}/${hoy.getFullYear()}`;
    }
    if (filtro === 'dia') {
      const parts = fecha.split('-');
      return `${parts[2]}/${parts[1]}/${parts[0]}`;
    }
    if (filtro === 'mes') return `Mes ${MESES[parseInt(mes) - 1]} ${anio}`;
    if (filtro === 'rango') {
      const fmtDate = (d) => { const p = d.split('-'); return `${p[2]}/${p[1]}/${p[0]}`; };
      return `Del ${fmtDate(fechaInicio)} Al ${fmtDate(fechaFin)}`;
    }
    return '';
  };

  const handleImprimir = () => {
    if (!reporte) return;
    const descripcionFiltro = getDescripcionFiltro();

    const generarTablaHTML = (titulo, items, total) => {
      let html = `<div style="margin-top:16px;"><p style="font-weight:bold;font-size:12pt;margin-bottom:6px;text-align:left;">${titulo}</p>`;
      html += '<table style="width:100%;border-collapse:collapse;border:1px solid #000;">';
      html += '<thead><tr style="background:#e5e7eb;">';
      html += '<th style="border:1px solid #000;padding:4px 8px;font-size:11pt;width:40px;">Nro</th>';
      html += '<th style="border:1px solid #000;padding:4px 8px;font-size:11pt;width:90px;">Fecha</th>';
      html += '<th style="border:1px solid #000;padding:4px 8px;font-size:11pt;">Paciente</th>';
      html += '<th style="border:1px solid #000;padding:4px 8px;font-size:11pt;">Muestra</th>';
      html += '<th style="border:1px solid #000;padding:4px 8px;font-size:11pt;width:80px;">Cod. Centro</th>';
      html += '<th style="border:1px solid #000;padding:4px 8px;font-size:11pt;width:60px;">Cantidad</th>';
      html += '<th style="border:1px solid #000;padding:4px 8px;font-size:11pt;width:70px;">Precio</th>';
      html += '<th style="border:1px solid #000;padding:4px 8px;font-size:11pt;width:80px;">Total (Bs.)</th>';
      html += '</tr></thead><tbody>';
      items.forEach((item, idx) => {
        const fechaFmt = item.fecha ? item.fecha.split('-').reverse().join('/') : '';
        html += '<tr>';
        html += `<td style="border:1px solid #000;padding:3px 8px;font-size:10pt;text-align:center;">${idx + 1}</td>`;
        html += `<td style="border:1px solid #000;padding:3px 8px;font-size:10pt;text-align:center;">${fechaFmt}</td>`;
        html += `<td style="border:1px solid #000;padding:3px 8px;font-size:10pt;">${item.paciente}</td>`;
        html += `<td style="border:1px solid #000;padding:3px 8px;font-size:10pt;">${item.muestra}</td>`;
        html += `<td style="border:1px solid #000;padding:3px 8px;font-size:10pt;text-align:center;">${item.cod_centro_salud || ''}</td>`;
        html += `<td style="border:1px solid #000;padding:3px 8px;font-size:10pt;text-align:center;">${item.cantidad}</td>`;
        html += `<td style="border:1px solid #000;padding:3px 8px;font-size:10pt;text-align:right;">${item.precio.toFixed(2)}</td>`;
        html += `<td style="border:1px solid #000;padding:3px 8px;font-size:10pt;text-align:right;">${item.total.toFixed(2)}</td>`;
        html += '</tr>';
      });
      html += `<tr style="background:#f3f4f6;font-weight:bold;">`;
      html += `<td colspan="7" style="border:1px solid #000;padding:4px 8px;font-size:11pt;text-align:right;">TOTAL:</td>`;
      html += `<td style="border:1px solid #000;padding:4px 8px;font-size:11pt;text-align:right;">${total.toFixed(2)}</td>`;
      html += '</tr></tbody></table></div>';
      return html;
    };

    const contenido = `<!DOCTYPE html><html><head><meta charset="utf-8"><title>Reporte Estadistica</title>
<style>
  @page { size: letter; margin: 18mm 15mm; }
  * { margin:0; padding:0; box-sizing:border-box; }
  body { font-family: 'Times New Roman', serif; font-size: 12pt; color: #000; }
  .page { width: 100%; max-width: 750px; margin: 0 auto; }
  .header { text-align: center; margin-bottom: 12px; }
  .header h3 { font-size: 11pt; font-weight: bold; margin: 2px 0; }
  .info { margin: 10px 0; font-size: 11pt; }
  .info p { margin: 3px 0; }
  @media print { body { -webkit-print-color-adjust: exact; print-color-adjust: exact; } }
</style></head><body>
<div class="page">
  <div class="header">
    <h3>UNIVERSIDAD MAYOR REAL Y PONTIFICIA DE SAN FRANCISCO XAVIER DE CHUQUISACA</h3>
    <h3>FACULTAD DE MEDICINA</h3>
    <h3>INSTITUTO DE ANATOMIA PATOLOGICA</h3>
  </div>
  <div class="info">
    <p><strong>Senores:</strong> ${reporte.centro_salud}</p>
    <p><strong>Periodo:</strong> ${descripcionFiltro}</p>
  </div>
  ${generarTablaHTML('CITOLOGIAS', reporte.citologias, reporte.total_citologias)}
  ${generarTablaHTML('BIOPSIAS', reporte.biopsias, reporte.total_biopsias)}
</div>
</body></html>`;

    const printWindow = window.open('', '_blank');
    printWindow.document.write(contenido);
    printWindow.document.close();
    printWindow.focus();
    setTimeout(() => printWindow.print(), 500);
  };

  return (
    <div className="space-y-6" data-testid="estadistica-page">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Reportes Estadisticos</h1>
        <p className="text-slate-600 mt-1">Generar reportes por centro de salud y periodo</p>
      </div>

      <Card className="border-slate-200">
        <CardHeader><CardTitle className="text-lg">Filtros del Reporte</CardTitle></CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Centro de Salud</Label>
              <Select value={centroSalud} onValueChange={setCentroSalud}>
                <SelectTrigger data-testid="select-centro-salud"><SelectValue placeholder="Seleccione centro de salud" /></SelectTrigger>
                <SelectContent>
                  {centrosSalud.map((c) => (<SelectItem key={c.codigo} value={c.codigo}>{c.nombre}</SelectItem>))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Tipo de Filtro</Label>
              <Select value={filtro} onValueChange={(v) => { setFiltro(v); setReporte(null); }}>
                <SelectTrigger data-testid="select-filtro"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="hoy">Hoy</SelectItem>
                  <SelectItem value="dia">Dia</SelectItem>
                  <SelectItem value="mes">Mes</SelectItem>
                  <SelectItem value="rango">Rango de Fechas</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          {filtro === 'dia' && (
            <div className="space-y-2">
              <Label>Fecha</Label>
              <Input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} data-testid="input-fecha" />
            </div>
          )}

          {filtro === 'mes' && (
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Mes</Label>
                <Select value={mes} onValueChange={setMes}>
                  <SelectTrigger data-testid="select-mes"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {MESES.map((m, i) => (<SelectItem key={i + 1} value={(i + 1).toString()}>{m}</SelectItem>))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Ano</Label>
                <Input type="number" value={anio} onChange={(e) => setAnio(e.target.value)} data-testid="input-anio" />
              </div>
            </div>
          )}

          {filtro === 'rango' && (
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Fecha Inicio</Label>
                <Input type="date" value={fechaInicio} onChange={(e) => setFechaInicio(e.target.value)} data-testid="input-fecha-inicio" />
              </div>
              <div className="space-y-2">
                <Label>Fecha Fin</Label>
                <Input type="date" value={fechaFin} onChange={(e) => setFechaFin(e.target.value)} data-testid="input-fecha-fin" />
              </div>
            </div>
          )}

          <Button onClick={handleGenerarReporte} className="w-full bg-primary-600 hover:bg-primary-700" data-testid="generar-reporte-button">
            <FileBarChart className="mr-2 h-4 w-4" />Generar Reporte
          </Button>
        </CardContent>
      </Card>

      {reporte && (
        <Card className="border-slate-200">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-lg">Resultado del Reporte</CardTitle>
            <Button onClick={handleImprimir} variant="outline" className="text-primary-600 border-primary-200 hover:bg-primary-50" data-testid="imprimir-reporte-button">
              <Printer className="mr-2 h-4 w-4" />Imprimir
            </Button>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="text-center space-y-1">
              <p className="font-bold text-sm">UNIVERSIDAD MAYOR REAL Y PONTIFICIA DE SAN FRANCISCO XAVIER DE CHUQUISACA</p>
              <p className="font-bold text-sm">FACULTAD DE MEDICINA</p>
              <p className="font-bold text-sm">INSTITUTO DE ANATOMIA PATOLOGICA</p>
            </div>
            <div className="text-sm space-y-1">
              <p><strong>Senores:</strong> {reporte.centro_salud}</p>
              <p><strong>Periodo:</strong> {getDescripcionFiltro()}</p>
            </div>

            <div>
              <h3 className="font-bold text-sm mb-2">CITOLOGIAS</h3>
              {reporte.citologias.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm border-collapse border border-slate-300">
                    <thead><tr className="bg-slate-100">
                      <th className="border border-slate-300 px-2 py-1 text-center w-10">Nro</th>
                      <th className="border border-slate-300 px-2 py-1 text-center w-24">Fecha</th>
                      <th className="border border-slate-300 px-2 py-1">Paciente</th>
                      <th className="border border-slate-300 px-2 py-1">Muestra</th>
                      <th className="border border-slate-300 px-2 py-1 text-center w-20">Cod. Centro</th>
                      <th className="border border-slate-300 px-2 py-1 text-center w-16">Cantidad</th>
                      <th className="border border-slate-300 px-2 py-1 text-right w-16">Precio</th>
                      <th className="border border-slate-300 px-2 py-1 text-right w-20">Total (Bs.)</th>
                    </tr></thead>
                    <tbody>
                      {reporte.citologias.map((c, i) => (
                        <tr key={i}>
                          <td className="border border-slate-300 px-2 py-1 text-center">{i + 1}</td>
                          <td className="border border-slate-300 px-2 py-1 text-center">{c.fecha}</td>
                          <td className="border border-slate-300 px-2 py-1">{c.paciente}</td>
                          <td className="border border-slate-300 px-2 py-1">{c.muestra}</td>
                          <td className="border border-slate-300 px-2 py-1 text-center">{c.cod_centro_salud}</td>
                          <td className="border border-slate-300 px-2 py-1 text-center">{c.cantidad}</td>
                          <td className="border border-slate-300 px-2 py-1 text-right">{c.precio.toFixed(2)}</td>
                          <td className="border border-slate-300 px-2 py-1 text-right">{c.total.toFixed(2)}</td>
                        </tr>
                      ))}
                      <tr className="bg-slate-100 font-bold">
                        <td colSpan="7" className="border border-slate-300 px-2 py-1 text-right">TOTAL:</td>
                        <td className="border border-slate-300 px-2 py-1 text-right">{reporte.total_citologias.toFixed(2)}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              ) : <p className="text-sm text-slate-500">Sin registros</p>}
            </div>

            <div>
              <h3 className="font-bold text-sm mb-2">BIOPSIAS</h3>
              {reporte.biopsias.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm border-collapse border border-slate-300">
                    <thead><tr className="bg-slate-100">
                      <th className="border border-slate-300 px-2 py-1 text-center w-10">Nro</th>
                      <th className="border border-slate-300 px-2 py-1 text-center w-24">Fecha</th>
                      <th className="border border-slate-300 px-2 py-1">Paciente</th>
                      <th className="border border-slate-300 px-2 py-1">Muestra</th>
                      <th className="border border-slate-300 px-2 py-1 text-center w-20">Cod. Centro</th>
                      <th className="border border-slate-300 px-2 py-1 text-center w-16">Cantidad</th>
                      <th className="border border-slate-300 px-2 py-1 text-right w-16">Precio</th>
                      <th className="border border-slate-300 px-2 py-1 text-right w-20">Total (Bs.)</th>
                    </tr></thead>
                    <tbody>
                      {reporte.biopsias.map((b, i) => (
                        <tr key={i}>
                          <td className="border border-slate-300 px-2 py-1 text-center">{i + 1}</td>
                          <td className="border border-slate-300 px-2 py-1 text-center">{b.fecha}</td>
                          <td className="border border-slate-300 px-2 py-1">{b.paciente}</td>
                          <td className="border border-slate-300 px-2 py-1">{b.muestra}</td>
                          <td className="border border-slate-300 px-2 py-1 text-center">{b.cod_centro_salud}</td>
                          <td className="border border-slate-300 px-2 py-1 text-center">{b.cantidad}</td>
                          <td className="border border-slate-300 px-2 py-1 text-right">{b.precio.toFixed(2)}</td>
                          <td className="border border-slate-300 px-2 py-1 text-right">{b.total.toFixed(2)}</td>
                        </tr>
                      ))}
                      <tr className="bg-slate-100 font-bold">
                        <td colSpan="7" className="border border-slate-300 px-2 py-1 text-right">TOTAL:</td>
                        <td className="border border-slate-300 px-2 py-1 text-right">{reporte.total_biopsias.toFixed(2)}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              ) : <p className="text-sm text-slate-500">Sin registros</p>}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};
