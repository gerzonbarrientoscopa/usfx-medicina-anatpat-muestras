import React, { useEffect, useState } from "react";
import { apiClient } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { toast } from "sonner";
import { Search, Printer } from "lucide-react";
import { Checkbox } from "@/components/ui/checkbox";
import { calcularEdad } from "@/lib/utils";

const INITIAL_BIOPSIA = {
  diagnostico_clinico: "",
  examen_macroscopico: "",
  examen_microscopico: "",
  diagnostico: "",
  sugerencias: "",
};

const INITIAL_CITOLOGIA = {
  resultado_muestra: "Satisfactorio",
  causa_insatisfactorio: "",
  diagnostico_clinico: "",
  bethesda: [],
  flora_microbiana_id: "",
  diagnostico: "",
  sugerencias: "",
};

export const ResultadosPage = () => {
  const [tipoEstudio, setTipoEstudio] = useState("Biopsia");
  const [numero, setNumero] = useState("");
  const [anio, setAnio] = useState(new Date().getFullYear().toString());
  const [aniosDisponibles, setAniosDisponibles] = useState([]);
  const [estudio, setEstudio] = useState(null);
  const [tiposFlora, setTiposFlora] = useState([]);
  const [bethesda, setBethesda] = useState([]);
  const [diagnosticos, setDiagnosticos] = useState([]);
  const [formBiopsia, setFormBiopsia] = useState({ ...INITIAL_BIOPSIA });
  const [formCitologia, setFormCitologia] = useState({ ...INITIAL_CITOLOGIA });

  useEffect(() => {
    fetchAniosDisponibles();
    fetchTiposFlora();
    fetchBethesda();
    fetchDiagnosticos();
  }, []);

  useEffect(() => {
    if (estudio && estudio.resultado) {
      if (tipoEstudio === "Biopsia") {
        setFormBiopsia({
          diagnostico_clinico: estudio.resultado.diagnostico_clinico || "",
          examen_macroscopico: estudio.resultado.examen_macroscopico || "",
          examen_microscopico: estudio.resultado.examen_microscopico || "",
          diagnostico: estudio.resultado.diagnostico || "",
          sugerencias: estudio.resultado.sugerencias || "",
        });
      } else {
        setFormCitologia({
          resultado_muestra:
            estudio.resultado.resultado_muestra || "Satisfactorio",
          causa_insatisfactorio: estudio.resultado.causa_insatisfactorio || "",
          diagnostico_clinico: estudio.resultado.diagnostico_clinico || "",
          bethesda: estudio.resultado.bethesda || [],
          flora_microbiana_id:
            estudio.resultado.flora_microbiana_id || "",
          diagnostico: estudio.resultado.diagnostico || "",
          sugerencias: estudio.resultado.sugerencias || "",
        });
      }
    }
  }, [estudio, tipoEstudio]);

  const resetEstudio = () => {
    setEstudio(null);
    setFormBiopsia({ ...INITIAL_BIOPSIA });
    setFormCitologia({ ...INITIAL_CITOLOGIA });
  };

  const handleTipoEstudioChange = (value) => {
    setTipoEstudio(value);
    resetEstudio();
  };

  const handleAnioChange = (value) => {
    setAnio(value);
    resetEstudio();
  };

  const handleNumeroChange = (e) => {
    setNumero(e.target.value.replace(/\D/g, "").slice(0, 4));
    resetEstudio();
  };

  const fetchAniosDisponibles = async () => {
    try {
      const paginaEstudios = await apiClient.get("/estudios?tam=100");
      const estudios = [...paginaEstudios.data];
      let numeroPagina = paginaEstudios.data.paginacion?.page || 1;
      const paginasDisponibles = Math.min(
        paginaEstudios.data.paginacion?.pages || 1,
        10,
      );
      while (numeroPagina < paginasDisponibles) {
        numeroPagina += 1;
        const siguiente = await paginaEstudios.data.cargarPagina(numeroPagina);
        estudios.push(...siguiente);
      }
      const anios = [
        ...new Set(estudios.map((estudio) => estudio.codigo.split("-")[2])),
      ];
      setAniosDisponibles(
        anios.length > 0 ? anios : [new Date().getFullYear().toString()],
      );
    } catch (error) {
      setAniosDisponibles([new Date().getFullYear().toString()]);
    }
  };

  const fetchTiposFlora = async () => {
    try {
      const response = await apiClient.get("/tipos-flora?vigente=true&tam=100");
      setTiposFlora(response.data);
    } catch (error) {
      console.error("Error loading flora types");
    }
  };

  const fetchBethesda = async () => {
    try {
      const response = await apiClient.get("/bethesda?vigente=true&tam=100");
      setBethesda(response.data);
    } catch (error) {
      console.error("Error loading bethesda");
    }
  };

  const fetchDiagnosticos = async () => {
    try {
      const response = await apiClient.get("/diagnosticos?vigente=true&tam=100");
      setDiagnosticos(response.data);
    } catch (error) {
      console.error("Error loading diagnosticos");
    }
  };

  const handleBuscar = async () => {
    if (!numero || numero.length !== 4) {
      toast.error("Ingrese un número de 4 dígitos");
      return;
    }
    const prefix = tipoEstudio === "Biopsia" ? "B" : "C";
    const codigo = `${prefix}-${numero}-${anio}`;
    try {
      const response = await apiClient.get(`/estudios/${codigo}`);
      setEstudio(response.data);      
      toast.success("Estudio encontrado.");
    } catch (error) {
      if (error.response?.status === 404) toast.error("Estudio no encontrado.");
      else toast.error("Error al buscar estudio.");
      setEstudio(null);
    }
  };

  const handleGuardarBiopsia = async () => {
    if (!estudio) return;
    try {
      const data = {
        ...formBiopsia,
        estudio_codigo: estudio.estudio.codigo,
        material: estudio.muestra?.nombre || "",
      };
      if (estudio.resultado) {
        await apiClient.put(
          `/resultados/biopsia/${estudio.estudio.codigo}`,
          data,
        );
        toast.success("Resultado actualizado.");
      } else {
        await apiClient.post("/resultados/biopsia", data);
        toast.success("Resultado guardado.");
      }
      handleBuscar();
    } catch (error) {
      const serverDetail = error.response?.data?.detail;
      if (Array.isArray(serverDetail)) {
        const primerError = serverDetail[0];
        const campo = primerError.loc
          ? primerError.loc[primerError.loc.length - 1]
          : "campo";
        toast.error(`Error en '${campo}': ${primerError.msg}`);
      } else if (typeof serverDetail === "string") {
        toast.error(serverDetail);
      } else {
        toast.error("Error al resultado.");
      }
    }
  };

  const handleGuardarCitologia = async () => {
    if (!estudio) return;
    try {      
      const data = { ...formCitologia, estudio_codigo: estudio.estudio.codigo };
      if (estudio.resultado) {
        await apiClient.put(`/resultados/citologia/${estudio.estudio.codigo}`,data);
        toast.success("Resultado actualizado.");
      } else {        
        await apiClient.post("/resultados/citologia", data);
        toast.success("Resultado guardado.");
      }
      handleBuscar();
    } catch (error) {
      const serverDetail = error.response?.data?.detail;
      if (Array.isArray(serverDetail)) {
        const primerError = serverDetail[0];
        const campo = primerError.loc
          ? primerError.loc[primerError.loc.length - 1]
          : "campo";
        toast.error(`Error en '${campo}': ${primerError.msg}`);
      } else if (typeof serverDetail === "string") {
        toast.error(serverDetail);
      } else {
        toast.error("Error al resultado.");
      }
    }
  };

  const handleFinalizar = async () => {
    if (!estudio || !estudio.resultado) return;
    if (
      !window.confirm(
        "Una vez finalizado no se podra editar. ¿Desea continuar?",
      )
    )
      return;
    try {
      const tipo = tipoEstudio === "Biopsia" ? "biopsia" : "citologia";
      await apiClient.put(
        `/resultados/${tipo}/${estudio.estudio.codigo}/finalizar`,
      );
      toast.success("Resultado finalizado.");
      handleBuscar();
    } catch (error) {      
      const serverDetail = error.response?.data?.detail;
      if (Array.isArray(serverDetail)) {
        const primerError = serverDetail[0];
        const campo = primerError.loc
          ? primerError.loc[primerError.loc.length - 1]
          : "campo";
        toast.error(`Error en '${campo}': ${primerError.msg}`);
      } else if (typeof serverDetail === "string") {
        toast.error(serverDetail);
      } else {
        toast.error("Error al resultado.");
      }
    }
  };

  const isFinalizado = estudio?.resultado?.finalizado === true;
  const hasResultado = !!estudio?.resultado;

  const toggleBethesda = (codigo) => {
    setFormCitologia((prev) => ({
      ...prev,
      bethesda: prev.bethesda.includes(codigo)
        ? prev.bethesda.filter((c) => c !== codigo)
        : [...prev.bethesda, codigo],
    }));
  };

  const handleSeleccionarDiagnostico = (texto) => {
    if (tipoEstudio === "Biopsia")
      setFormBiopsia((prev) => ({ ...prev, diagnostico: texto }));
    else setFormCitologia((prev) => ({ ...prev, diagnostico: texto }));
  };

  const formatFechaLarga = (fechaStr) => {
    if (!fechaStr) return "";
    const meses = [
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
    const d = new Date(fechaStr + "T12:00:00");
    return `${d.getDate()} de ${meses[d.getMonth()]} de ${d.getFullYear()}`;
  };

  const handleImprimir = () => {
    if (!estudio) return;
    const { paciente, muestra, centro_salud } = estudio;
    const est = estudio.estudio;
    const edad = calcularEdad(paciente.fecha_nacimiento);
    const nombrePaciente =
      `${paciente.apellido_paterno} ${paciente.apellido_materno} ${paciente.nombres}`.toUpperCase();
    const hoy = formatFechaLarga(new Date().toISOString().split("T")[0]);

    let contenido = "";

    if (tipoEstudio === "Biopsia") {
      contenido = generarBiopsiaHTML({
        codigo: est.codigo,
        nombrePaciente,
        sexo: paciente.sexo,
        edad,
        solicitante: est.medico_solicitante,
        fecha: est.fecha_recepcion,
        procedencia: centro_salud?.nombre || "",
        material: muestra?.nombre || "",
        diagnostico_clinico: formBiopsia.diagnostico_clinico,
        examen_macroscopico: formBiopsia.examen_macroscopico,
        examen_microscopico: formBiopsia.examen_microscopico,
        diagnostico: formBiopsia.diagnostico,
        hoy,
      });
    } else {
      const floraNombre =
        tiposFlora.find(
          (f) => f.id === formCitologia.flora_microbiana_id,
        )?.tipo || "";
      contenido = generarCitologiaHTML({
        codigo: est.codigo,
        nombrePaciente,
        edad,
        solicitante: est.medico_solicitante,
        procedencia: centro_salud?.nombre || "",
        fechaRecepcion: formatFechaLarga(est.fecha_recepcion),
        fechaInforme: hoy,
        resultadoMuestra: formCitologia.resultado_muestra,
        causaInsatisfactorio: formCitologia.causa_insatisfactorio,
        datosClinicosValue: formCitologia.diagnostico_clinico,
        bethesdaSeleccionados: formCitologia.bethesda,
        bethesdaOpciones: bethesda,
        floraMicrobiana: floraNombre,
        diagnostico: formCitologia.diagnostico,
        sugerencias: formCitologia.sugerencias,
      });
    }

    const printWindow = window.open("", "_blank");
    printWindow.document.write(contenido);
    printWindow.document.close();
    printWindow.focus();
    setTimeout(() => printWindow.print(), 500);
  };

  return (
    <div className="space-y-6" data-testid="resultados-page">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Resultados</h1>
        <p className="text-slate-600 mt-1">Llenar resultados de estudios</p>
      </div>

      <Card className="border-slate-200">
        <CardHeader>
          <CardTitle className="text-lg">Buscar Estudio</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="space-y-2">
              <Label>Tipo de Estudio</Label>
              <Select
                value={tipoEstudio}
                onValueChange={handleTipoEstudioChange}
              >
                <SelectTrigger data-testid="select-tipo-estudio">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="Biopsia">Biopsia</SelectItem>
                  <SelectItem value="Citologia">Citologia</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Numero (4 digitos)</Label>
              <Input
                placeholder="0001"
                value={numero}
                onChange={handleNumeroChange}
                data-testid="numero-estudio-input"
                maxLength={4}
              />
            </div>
            <div className="space-y-2">
              <Label>Año</Label>
              <Select value={anio} onValueChange={handleAnioChange}>
                <SelectTrigger data-testid="select-anio">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {aniosDisponibles.map((a) => (
                    <SelectItem key={a} value={a}>
                      {a}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex items-end">
              <Button
                onClick={handleBuscar}
                data-testid="buscar-estudio-button"
                className="w-full bg-primary-600 hover:bg-primary-700"
              >
                <Search className="mr-2 h-4 w-4" />
                Buscar
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {estudio && (
        <Card className="border-slate-200">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-lg">Informacion del Estudio</CardTitle>
            {isFinalizado && (
              <Button
                onClick={handleImprimir}
                variant="outline"
                data-testid="imprimir-button"
                className="text-primary-600 border-primary-200 hover:bg-primary-50"
              >
                <Printer className="mr-2 h-4 w-4" />
                Imprimir
              </Button>
            )}
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <p className="font-medium text-slate-700">Codigo:</p>
                <p className="text-slate-900">{estudio.estudio.codigo}</p>
              </div>
              <div>
                <p className="font-medium text-slate-700">Paciente:</p>
                <p className="text-slate-900">
                  {estudio.paciente.nombres} {estudio.paciente.apellido_paterno}{" "}
                  {estudio.paciente.apellido_materno}
                </p>
              </div>
              <div>
                <p className="font-medium text-slate-700">Sexo:</p>
                <p className="text-slate-900">{estudio.paciente.sexo}</p>
              </div>
              <div>
                <p className="font-medium text-slate-700">Edad:</p>
                <p className="text-slate-900">
                  {calcularEdad(estudio.paciente.fecha_nacimiento)} anos
                </p>
              </div>
              <div>
                <p className="font-medium text-slate-700">Solicitante:</p>
                <p className="text-slate-900">
                  {estudio.estudio.medico_solicitante}
                </p>
              </div>
              <div>
                <p className="font-medium text-slate-700">Centro de Salud:</p>
                <p className="text-slate-900">
                  {estudio.centro_salud?.nombre || "N/A"}
                </p>
              </div>
              <div>
                <p className="font-medium text-slate-700">Fecha Recepcion:</p>
                <p className="text-slate-900">
                  {estudio.estudio.fecha_recepcion}
                </p>
              </div>
              <div>
                <p className="font-medium text-slate-700">Muestra:</p>
                <p className="text-slate-900">
                  {estudio.muestra?.nombre || "N/A"}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {estudio && tipoEstudio === "Biopsia" && (
        <Card className="border-slate-200">
          <CardHeader>
            <CardTitle className="text-lg">Resultado de Biopsia</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Material</Label>
              <Input
                value={estudio.muestra?.nombre || ""}
                disabled
                className="bg-slate-100"
                data-testid="material-biopsia"
              />
            </div>
            <div className="space-y-2">
              <Label>Diagnostico Clinico</Label>
              <Textarea
                value={formBiopsia.diagnostico_clinico}
                onChange={(e) =>
                  setFormBiopsia({
                    ...formBiopsia,
                    diagnostico_clinico: e.target.value,
                  })
                }
                disabled={isFinalizado}
                data-testid="diagnostico-clinico-biopsia"
                rows={3}
              />
            </div>
            <div className="space-y-2">
              <Label>Examen Macroscopico</Label>
              <Textarea
                value={formBiopsia.examen_macroscopico}
                onChange={(e) =>
                  setFormBiopsia({
                    ...formBiopsia,
                    examen_macroscopico: e.target.value,
                  })
                }
                disabled={isFinalizado}
                data-testid="examen-macroscopico"
                rows={4}
              />
            </div>
            <div className="space-y-2">
              <Label>Examen Microscopico</Label>
              <Textarea
                value={formBiopsia.examen_microscopico}
                onChange={(e) =>
                  setFormBiopsia({
                    ...formBiopsia,
                    examen_microscopico: e.target.value,
                  })
                }
                disabled={isFinalizado}
                data-testid="examen-microscopico"
                rows={4}
              />
            </div>
            <div className="space-y-2">
              <Label>Diagnostico</Label>
              <Textarea
                value={formBiopsia.diagnostico}
                onChange={(e) =>
                  setFormBiopsia({
                    ...formBiopsia,
                    diagnostico: e.target.value,
                  })
                }
                disabled={isFinalizado}
                data-testid="diagnostico-biopsia"
                rows={3}
              />
              {!isFinalizado && diagnosticos.length > 0 && (
                <div className="mt-2">
                  <Label className="text-xs text-slate-500">
                    Diagnosticos predefinidos:
                  </Label>
                  <div className="flex flex-wrap gap-2 mt-2">
                    {diagnosticos.map((diag) => (
                      <Button
                        key={diag.id}
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() =>
                          handleSeleccionarDiagnostico(diag.diagnostico)
                        }
                        data-testid={`diagnostico-preset-${diag.id}`}
                        className="text-xs"
                      >
                        {diag.diagnostico}
                      </Button>
                    ))}
                  </div>
                </div>
              )}
            </div>
            <div className="space-y-2">
              <Label>Sugerencias</Label>
              <Textarea
                value={formBiopsia.sugerencias}
                onChange={(e) =>
                  setFormBiopsia({
                    ...formBiopsia,
                    sugerencias: e.target.value,
                  })
                }
                disabled={isFinalizado}
                data-testid="sugerencias-biopsia"
                rows={3}
              />
            </div>
            {isFinalizado ? (
              <div
                className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 text-center text-sm text-emerald-700 font-medium"
                data-testid="finalizado-badge"
              >
                Resultado finalizado
              </div>
            ) : (
              <div className="flex gap-3">
                <Button
                  onClick={handleGuardarBiopsia}
                  data-testid="guardar-biopsia-button"
                  className="flex-1 bg-primary-600 hover:bg-primary-700"
                >
                  {hasResultado ? "Actualizar Resultado" : "Guardar Resultado"}
                </Button>
                {hasResultado && (
                  <Button
                    onClick={handleFinalizar}
                    data-testid="finalizar-button"
                    variant="outline"
                    className="text-emerald-700 border-emerald-300 hover:bg-emerald-50"
                  >
                    Finalizar
                  </Button>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {estudio && tipoEstudio === "Citologia" && (
        <Card className="border-slate-200">
          <CardHeader>
            <CardTitle className="text-lg">Resultado de Citologia</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Resultado Muestra</Label>
              <Select
                value={formCitologia.resultado_muestra}
                onValueChange={(value) =>
                  setFormCitologia({
                    ...formCitologia,
                    resultado_muestra: value,
                  })
                }
                disabled={isFinalizado}
              >
                <SelectTrigger
                  data-testid="resultado-muestra-select"
                  disabled={isFinalizado}
                >
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="Satisfactorio">Satisfactorio</SelectItem>
                  <SelectItem value="Insatisfactorio">
                    Insatisfactorio
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>
            {formCitologia.resultado_muestra === "Insatisfactorio" && (
              <div className="space-y-2">
                <Label>Causa</Label>
                <Textarea
                  value={formCitologia.causa_insatisfactorio}
                  onChange={(e) =>
                    setFormCitologia({
                      ...formCitologia,
                      causa_insatisfactorio: e.target.value,
                    })
                  }
                  disabled={isFinalizado}
                  data-testid="causa-insatisfactorio"
                  rows={2}
                />
              </div>
            )}
            <div className="space-y-2">
              <Label>Datos Clinicos</Label>
              <Textarea
                value={formCitologia.diagnostico_clinico}
                onChange={(e) =>
                  setFormCitologia({
                    ...formCitologia,
                    diagnostico_clinico: e.target.value,
                  })
                }
                disabled={isFinalizado}
                data-testid="diagnostico-clinico-citologia"
                rows={3}
              />
            </div>
            <div className="space-y-2">
              <Label>BETHESDA (seleccion multiple)</Label>
              <div className="border border-slate-200 rounded-lg p-4 space-y-2 max-h-48 overflow-y-auto">
                {bethesda.map((item) => (
                  <div key={item.id} className="flex items-center space-x-2">
                    <Checkbox
                      id={`beth-${item.id}`}
                      checked={formCitologia.bethesda.includes(item.id)}
                      onCheckedChange={() => toggleBethesda(item.id)}
                      disabled={isFinalizado}
                      data-testid={`bethesda-checkbox-${item.id}`}
                    />
                    <Label
                      htmlFor={`beth-${item.id}`}
                      className="cursor-pointer"
                    >
                      {item.tipo}
                    </Label>
                  </div>
                ))}
              </div>
            </div>
            <div className="space-y-2">
              <Label>Flora Microbiana</Label>              
              <Select
                value={formCitologia.flora_microbiana_id ? String(formCitologia.flora_microbiana_id) : ""}
                onValueChange={(value) =>
                  setFormCitologia({
                    ...formCitologia,
                    flora_microbiana_id: value,
                  })
                }
                disabled={isFinalizado}
              >
                <SelectTrigger
                  data-testid="flora-microbiana-select"
                  disabled={isFinalizado}
                >
                  <SelectValue placeholder="Seleccione flora" />
                </SelectTrigger>
                <SelectContent>
                  {tiposFlora.map((flora) => (
                    <SelectItem key={flora.id} value={String(flora.id)}>
                      {flora.tipo}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Resultado</Label>
              <Textarea
                value={formCitologia.diagnostico}
                onChange={(e) =>
                  setFormCitologia({
                    ...formCitologia,
                    diagnostico: e.target.value,
                  })
                }
                disabled={isFinalizado}
                data-testid="diagnostico-citologia"
                rows={3}
              />
              {!isFinalizado && diagnosticos.length > 0 && (
                <div className="mt-2">
                  <Label className="text-xs text-slate-500">
                    Diagnosticos predefinidos:
                  </Label>
                  <div className="flex flex-wrap gap-2 mt-2">
                    {diagnosticos.map((diag) => (
                      <Button
                        key={diag.id}
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() =>
                          handleSeleccionarDiagnostico(diag.diagnostico)
                        }
                        data-testid={`diagnostico-preset-${diag.id}`}
                        className="text-xs"
                      >
                        {diag.diagnostico}
                      </Button>
                    ))}
                  </div>
                </div>
              )}
            </div>
            <div className="space-y-2">
              <Label>Sugerencias</Label>
              <Textarea
                value={formCitologia.sugerencias}
                onChange={(e) =>
                  setFormCitologia({
                    ...formCitologia,
                    sugerencias: e.target.value,
                  })
                }
                disabled={isFinalizado}
                data-testid="sugerencias-citologia"
                rows={3}
              />
            </div>
            {isFinalizado ? (
              <div
                className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 text-center text-sm text-emerald-700 font-medium"
                data-testid="finalizado-badge"
              >
                Resultado finalizado
              </div>
            ) : (
              <div className="flex gap-3">
                <Button
                  onClick={handleGuardarCitologia}
                  data-testid="guardar-citologia-button"
                  className="flex-1 bg-primary-600 hover:bg-primary-700"
                >
                  {hasResultado ? "Actualizar Resultado" : "Guardar Resultado"}
                </Button>
                {hasResultado && (
                  <Button
                    onClick={handleFinalizar}
                    data-testid="finalizar-button"
                    variant="outline"
                    className="text-emerald-700 border-emerald-300 hover:bg-emerald-50"
                  >
                    Finalizar
                  </Button>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
};

function generarBiopsiaHTML({
  codigo,
  nombrePaciente,
  sexo,
  edad,
  solicitante,
  fecha,
  procedencia,
  material,
  diagnostico_clinico,
  examen_macroscopico,
  examen_microscopico,
  diagnostico,
  hoy,
}) {
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><title>Examen Anatomopatologico - ${codigo}</title>
<style>
  @page { size: letter; margin: 20mm 18mm 20mm 18mm; }
  * { margin:0; padding:0; box-sizing:border-box; }
  body { font-family: 'Times New Roman', serif; font-size: 12pt; color: #000; }
  .page { width: 100%; max-width: 720px; margin: 0 auto; }
  .header { text-align: center; margin-bottom: 6px; }
  .header-row { display: flex; align-items: center; justify-content: center; gap: 12px; margin-bottom: 4px; }
  .header h2 { font-family: 'Times New Roman', serif; font-size: 14pt; font-style: italic; margin: 0; }
  .header h3 { font-size: 11pt; font-weight: bold; margin: 2px 0; }
  .title-bar { background: #9ca3af; color: #000; text-align: center; font-weight: bold; font-size: 13pt; padding: 4px 0; margin: 8px 0; letter-spacing: 1px; }
  .codigo-row { text-align: right; font-weight: bold; font-size: 12pt; margin-bottom: 6px; }
  .codigo-row span { border: 1px solid #000; padding: 2px 10px; }
  .info-table { width: 100%; border-collapse: collapse; margin-bottom: 4px; }
  .info-table td { padding: 3px 4px; font-size: 11pt; }
  .info-table .lbl { font-weight: bold; width: 130px; white-space: nowrap; }
  .info-table .val { border-bottom: 1px solid #000; }
  .separator { border-top: 1px solid #000; margin: 6px 0; }
  .campo-table { width: 100%; border-collapse: collapse; }
  .campo-table td { padding: 4px 6px; vertical-align: top; font-size: 11pt; border: 1px solid #666; }
  .campo-table .campo-lbl { font-weight: bold; width: 180px; background: #f3f4f6; text-align: left; }
  .campo-table .campo-val { text-align: justify; }
  .footer { margin-top: 50px; display: flex; justify-content: space-between; align-items: flex-end; }
  .firma { text-align: center; font-size: 10pt; }
  .firma-linea { border-top: 1px solid #000; width: 200px; margin: 0 auto 4px; }
  .fecha-lugar { font-size: 11pt; }
  @media print { body { -webkit-print-color-adjust: exact; print-color-adjust: exact; } }
</style></head><body>
<div class="page">
  <div class="header">
    <h2>Universidad Mayor, Real y Pontificia de</h2>
    <h2>San Francisco Xavier de Chuquisaca</h2>
    <h3>FACULTAD DE MEDICINA</h3>
    <h3>INSTITUTO DE ANATOMIA PATOLOGICA</h3>
  </div>
  <div class="title-bar">EXAMEN ANATOMOPATOLOGICO</div>
  <div class="codigo-row">CODIGO &nbsp; <span>${codigo}</span></div>
  <table class="info-table">
    <tr>
      <td class="lbl">PACIENTE:</td><td class="val">${nombrePaciente}</td>
      <td class="lbl" style="width:50px">SEXO:</td><td class="val" style="width:80px">${sexo}</td>
      <td class="lbl" style="width:50px">EDAD:</td><td class="val" style="width:40px; text-align:center">${edad}</td>
    </tr>
    <tr>
      <td class="lbl">SOLICITANTE Dr.(a):</td><td class="val">${(solicitante || "").toUpperCase()}</td>
      <td class="lbl" style="width:50px">FECHA:</td><td class="val" colspan="3">${fecha}</td>
    </tr>
    <tr>
      <td class="lbl">PROCEDENCIA:</td><td class="val" colspan="5">${(procedencia || "").toUpperCase()}</td>
    </tr>
  </table>
  <div class="separator"></div>
  <table class="campo-table">
    <tr><td class="campo-lbl">MATERIAL<br>(Naturaleza de la muestra)</td><td class="campo-val">${(material || "").toUpperCase()}</td></tr>
    <tr><td class="campo-lbl">DIAGNOSTICO CLINICO:</td><td class="campo-val">${diagnostico_clinico || ""}</td></tr>
    <tr><td class="campo-lbl">EXAMEN MACROSCOPICO:</td><td class="campo-val">${examen_macroscopico || ""}</td></tr>
    <tr><td class="campo-lbl">EXAMEN MICROSCOPICO:</td><td class="campo-val">${examen_microscopico || ""}</td></tr>
    <tr><td class="campo-lbl">DIAGNOSTICO:</td><td class="campo-val" style="font-weight:bold">${diagnostico || ""}</td></tr>
  </table>
  <div class="footer">
    <div class="firma">
      <div class="firma-linea"></div>
      <strong>Medico Patologo</strong><br>
      Instituto de Anatomia Patologica<br>
      U.S.F.X.CH.
    </div>
    <div class="fecha-lugar">Sucre, &nbsp; ${hoy}</div>
  </div>
</div>
</body></html>`;
}

function generarCitologiaHTML({
  codigo,
  nombrePaciente,
  edad,
  solicitante,
  procedencia,
  fechaRecepcion,
  fechaInforme,
  resultadoMuestra,
  causaInsatisfactorio,
  datosClinicosValue,
  bethesdaSeleccionados,
  bethesdaOpciones,
  floraMicrobiana,
  diagnostico,
  sugerencias,
}) {
  const bethesdaMap = {};
  bethesdaOpciones.forEach((b) => {
    bethesdaMap[b.id] = b.tipo;
  });

  const cols = 4;
  let bethesdaHTML =
    '<table style="width:100%;border-collapse:collapse;border:1px solid #000;margin:8px 0;">';
  bethesdaHTML +=
    '<tr><td colspan="' +
    cols +
    '" style="text-align:center;font-weight:bold;padding:4px;border-bottom:1px solid #000;font-size:12pt;">BETHESDA</td></tr>';
  for (let i = 0; i < bethesdaOpciones.length; i += cols) {
    bethesdaHTML += "<tr>";
    for (let j = 0; j < cols; j++) {
      const item = bethesdaOpciones[i + j];
      if (item) {
        const checked = bethesdaSeleccionados.includes(item.id);
        bethesdaHTML +=
          '<td style="padding:3px 6px;font-size:10pt;border:1px solid #ccc;">' +
          item.tipo +
          ' <span style="border:1px solid #000;display:inline-block;width:14px;height:14px;text-align:center;font-weight:bold;line-height:14px;vertical-align:middle;">' +
          (checked ? "X" : "&nbsp;") +
          "</span></td>";
      } else {
        bethesdaHTML += '<td style="border:1px solid #ccc;"></td>';
      }
    }
    bethesdaHTML += "</tr>";
  }
  bethesdaHTML += "</table>";

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><title>Examen Citopatologico - ${codigo}</title>
<style>
  @page { size: letter; margin: 20mm 18mm 20mm 18mm; }
  * { margin:0; padding:0; box-sizing:border-box; }
  body { font-family: 'Times New Roman', serif; font-size: 12pt; color: #000; }
  .page { width: 100%; max-width: 720px; margin: 0 auto; }
  .header { text-align: center; margin-bottom: 6px; }
  .header h3 { font-size: 11pt; font-weight: bold; margin: 2px 0; }
  .title-bar { background: #9ca3af; color: #000; text-align: center; font-weight: bold; font-size: 12pt; padding: 3px 0; margin: 6px 0; }
  .info-table { width: 100%; border-collapse: collapse; margin-bottom: 2px; }
  .info-table td { padding: 3px 4px; font-size: 11pt; }
  .info-table .lbl { font-weight: bold; white-space: nowrap; }
  .info-table .val { border-bottom: 1px solid #000; }
  .registro-box { border: 1px solid #000; padding: 2px 8px; font-weight: bold; }
  .campo-row { margin: 6px 0; }
  .campo-row .lbl { font-weight: bold; font-size: 11pt; }
  .campo-box { border: 1px solid #000; padding: 6px 8px; min-height: 40px; font-size: 11pt; margin-top: 2px; text-align: justify; }
  .footer { margin-top: 40px; text-align: center; }
  .firma { text-align: center; font-size: 10pt; }
  .firma-linea { border-top: 1px solid #000; width: 200px; margin: 0 auto 4px; }
  @media print { body { -webkit-print-color-adjust: exact; print-color-adjust: exact; } }
</style></head><body>
<div class="page">
  <div class="header">
    <h3>UNIVERSIDAD MAYOR, REAL PONTIFICIA DE SAN FRANCISCO XAVIER DE CHUQUISACA</h3>
    <h3>INSTITUTO DE ANATOMIA PATOLOGICA</h3>
  </div>
  <div class="title-bar">EXAMEN CITOPATOLOGICO</div>
  <table class="info-table">
    <tr>
      <td class="lbl">PACIENTE:</td><td class="val">${nombrePaciente}</td>
      <td style="width:30px; text-align:center">${edad}</td>
      <td class="lbl">REGISTRO:</td><td><span class="registro-box">${codigo}</span></td>
    </tr>
    <tr>
      <td class="lbl">Solicitante Dr.(a):</td><td class="val">${(solicitante || "").toUpperCase()}</td>
      <td></td>
      <td class="lbl">Procedencia:</td><td class="val">${(procedencia || "").toUpperCase()}</td>
    </tr>
    <tr>
      <td class="lbl">RECEPCION:</td><td class="val">${fechaRecepcion}</td>
      <td></td>
      <td class="lbl">FECHA INFORME:</td><td class="val">${fechaInforme}</td>
    </tr>
    <tr>
      <td class="lbl">MUESTRA:</td><td class="val">${resultadoMuestra === "Satisfactorio" ? "SATISFACTORIA" : "INSATISFACTORIA"}</td>
      <td></td>
      <td class="lbl">CAUSA:</td><td class="val">${causaInsatisfactorio || ""}</td>
    </tr>
  </table>
  <div class="campo-row"><span class="lbl">DATOS CLINICOS:</span></div>
  <div class="campo-box">${datosClinicosValue || ""}</div>
  ${bethesdaHTML}
  <table class="info-table"><tr><td class="lbl">FLORA MICROBIANA:</td><td class="val">${(floraMicrobiana || "").toUpperCase()}</td></tr></table>
  <div class="campo-row" style="margin-top:8px"><span class="lbl">RESULTADO:</span></div>
  <div class="campo-box">${diagnostico || ""}</div>
  <div class="campo-row" style="margin-top:6px"><span class="lbl">SUGERENCIA:</span></div>
  <div class="campo-box" style="min-height:30px">${sugerencias || ""}</div>
  <div class="footer">
    <div class="firma">
      <div class="firma-linea"></div>
      <strong>Citotecnologo(a)</strong><br>
      Instituto Anatomia Patologica
    </div>
  </div>
</div>
</body></html>`;
}
