import React, { useEffect, useState, useRef } from "react";
import { apiClient } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { toast } from "sonner";
import { Plus, Phone, Search, X } from "lucide-react";
import { calcularEdad } from "@/lib/utils";

export const RecepcionPage = () => {
  const [tiposMuestras, setTiposMuestras] = useState([]);
  const [muestras, setMuestras] = useState([]);
  const [tarifas, setTarifas] = useState([]);
  const [pacientes, setPacientes] = useState([]);
  const [centrosSalud, setCentrosSalud] = useState([]);

  const [selectedTipo, setSelectedTipo] = useState("");
  const [selectedMuestra, setSelectedMuestra] = useState("");
  const [selectedTarifa, setSelectedTarifa] = useState("");
  const [aplicarDescuento, setAplicarDescuento] = useState(false);
  const [cantidad, setCantidad] = useState(1);
  const [selectedPaciente, setSelectedPaciente] = useState("");
  const [pacienteData, setPacienteData] = useState(null);
  const [searchPaciente, setSearchPaciente] = useState("");
  const [showPacienteDropdown, setShowPacienteDropdown] = useState(false);
  const [filteredPacientes, setFilteredPacientes] = useState([]);
  const pacienteRef = useRef(null);
  const [fecha, setFecha] = useState(new Date().toISOString().split("T")[0]);
  const [medicoSolicitante, setMedicoSolicitante] = useState("");
  const [centroSalud, setCentroSalud] = useState("");
  const [codFacturaCentro, setCodFacturaCentro] = useState("");

  const [openNuevoPaciente, setOpenNuevoPaciente] = useState(false);
  const [openTelefono, setOpenTelefono] = useState(false);
  const [nuevoTelefono, setNuevoTelefono] = useState("");

  const [formPaciente, setFormPaciente] = useState({
    ci: "",
    apellido_paterno: "",
    apellido_materno: "",
    nombres: "",
    sexo: "Masculino",
    fecha_nacimiento: "",
    direccion: "",
    telefono: "",
  });

  useEffect(() => {
    fetchTiposMuestras();
    fetchPacientes();
    fetchCentrosSalud();
  }, []);

  useEffect(() => {
    if (selectedTipo) {
      fetchMuestras(selectedTipo);
    }
  }, [selectedTipo]);

  useEffect(() => {
    if (selectedMuestra) {
      fetchTarifas(selectedMuestra);
    }
  }, [selectedMuestra]);

  useEffect(() => {
    if (selectedPaciente) {
      const paciente = pacientes.find((p) => p.ci === selectedPaciente);
      setPacienteData(paciente);
    }
  }, [selectedPaciente, pacientes]);

  const fetchTiposMuestras = async () => {
    try {
      const response = await apiClient.get("/tipos-muestras?tam=100");
      setTiposMuestras(response.data);
    } catch (error) {
      toast.error("Error al cargar tipos de muestras");
    }
  };

  const fetchMuestras = async (tipoId) => {
    try {
      const response = await apiClient.get(
        `/muestras?tipo_muestra_id=${tipoId}&tam=100`,
      );
      setMuestras(response.data);
    } catch (error) {
      toast.error("Error al cargar muestras");
    }
  };

  const fetchTarifas = async (muestraId) => {
    try {
      const response = await apiClient.get(
        `/tarifas?muestra_id=${muestraId}&vigente=true&tam=100`,
      );
      setTarifas(response.data);
    } catch (error) {
      toast.error("Error al cargar tarifas");
    }
  };

  const fetchPacientes = async (search = "") => {
    try {
      const url = search ? `/pacientes?search=${search}` : "/pacientes";
      const separador = url.includes("?") ? "&" : "?";
      const response = await apiClient.get(`${url}${separador}tam=100`);
      setPacientes(response.data);
    } catch (error) {
      toast.error("Error al cargar pacientes");
    }
  };

  const fetchCentrosSalud = async () => {
    try {
      const response = await apiClient.get("/centros-salud?tam=100");
      setCentrosSalud(response.data);
    } catch (error) {
      toast.error("Error al cargar centros de salud");
    }
  };

  const handleSearchPaciente = (value) => {
    setSearchPaciente(value);
    setSelectedPaciente("");
    setPacienteData(null);
    if (value.length >= 2) {
      fetchPacientes(value);
      setShowPacienteDropdown(true);
    } else if (value.length === 0) {
      setFilteredPacientes([]);
      setShowPacienteDropdown(false);
    }
  };

  useEffect(() => {
    if (searchPaciente.length >= 2) {
      setFilteredPacientes(pacientes);
    }
  }, [pacientes, searchPaciente]);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (pacienteRef.current && !pacienteRef.current.contains(e.target)) {
        setShowPacienteDropdown(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleSelectPaciente = (paciente) => {
    setSelectedPaciente(paciente.ci);
    setPacienteData(paciente);
    setSearchPaciente(
      `${paciente.ci} - ${paciente.apellido_paterno} ${paciente.apellido_materno} ${paciente.nombres}`,
    );
    setShowPacienteDropdown(false);
  };

  const handleClearPaciente = () => {
    setSelectedPaciente("");
    setPacienteData(null);
    setSearchPaciente("");
    setFilteredPacientes([]);
    setShowPacienteDropdown(false);
  };

  const handleSubmitNuevoPaciente = async (e) => {
    e.preventDefault();
    try {
      const response = await apiClient.post("/pacientes", formPaciente);
      toast.success("Paciente registrado");
      await fetchPacientes();
      setSelectedPaciente(response.data.ci);
      setPacienteData(response.data);
      setSearchPaciente(
        `${response.data.ci} - ${response.data.apellido_paterno} ${response.data.apellido_materno} ${response.data.nombres}`,
      );
      setShowPacienteDropdown(false);
      setOpenNuevoPaciente(false);
      setFormPaciente({
        ci: "",
        apellido_paterno: "",
        apellido_materno: "",
        nombres: "",
        sexo: "Masculino",
        fecha_nacimiento: "",
        direccion: "",
        telefono: "",
      });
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
        toast.error("Error al registrar paciente.");
      }
    }
  };

  const handleActualizarTelefono = async () => {
    if (!selectedPaciente) return;
    try {
      await apiClient.patch(`/pacientes/${selectedPaciente}/telefono`, {
        telefono: nuevoTelefono,
      });
      toast.success("Teléfono actualizado");
      await fetchPacientes();
      setOpenTelefono(false);
      setNuevoTelefono("");
    } catch (error) {
      toast.error("Error al actualizar teléfono");
    }
  };

  const handleRegistrarEstudio = async () => {
    if (
      !selectedTarifa ||
      !selectedPaciente ||
      !medicoSolicitante ||
      !centroSalud
    ) {
      toast.error("Complete todos los campos requeridos");
      return;
    }

    const tarifaSeleccionada = tarifas.find((t) => t.id === selectedTarifa);
    const muestraSeleccionada = muestras.find((m) => m.id === selectedMuestra);

    if (!tarifaSeleccionada || !muestraSeleccionada) {
      toast.error("Error en la selección");
      return;
    }

    const precioFinal =
      cantidad * tarifaSeleccionada.precio -
      (aplicarDescuento && tarifaSeleccionada.monto_descuento > 0
        ? tarifaSeleccionada.monto_descuento
        : 0);

    try {
      const response = await apiClient.post("/estudios", {
        tipo_estudio: muestraSeleccionada.tipo_estudio,
        paciente_ci: selectedPaciente,
        muestra_id: selectedMuestra,
        tarifa_id: selectedTarifa,
        cantidad: cantidad,
        precio_final: precioFinal,
        medico_solicitante: medicoSolicitante,
        centro_salud_id: centroSalud,
        cod_factura_centro: codFacturaCentro,
      });

      toast.success(`Estudio registrado con código: ${response.data.codigo}`);

      // Reset form
      setSelectedTipo("");
      setSelectedMuestra("");
      setSelectedTarifa("");
      setAplicarDescuento(false);
      setCantidad(1);
      setSelectedPaciente("");
      setPacienteData(null);
      setSearchPaciente("");
      setFilteredPacientes([]);
      setShowPacienteDropdown(false);
      setMedicoSolicitante("");
      setCentroSalud("");
      setCodFacturaCentro("");
      setFecha(new Date().toISOString().split("T")[0]);
    } catch (error) {
      toast.error(error.response?.data?.detail || "Error al registrar estudio");
    }
  };

  const tarifaSeleccionada = tarifas.find((t) => t.id === selectedTarifa);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">
          Recepción de Estudios
        </h1>
        <p className="text-slate-600 mt-1">Registro de nuevos estudios</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Selección de Muestra y Tarifa */}
        <Card className="border-slate-200">
          <CardHeader>
            <CardTitle className="text-lg">
              Selección de Muestra y Tarifa
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Tipo de Muestra</Label>
              <Select value={selectedTipo} onValueChange={setSelectedTipo}>
                <SelectTrigger data-testid="select-tipo-muestra">
                  <SelectValue placeholder="Seleccione tipo de muestra" />
                </SelectTrigger>
                <SelectContent>
                  {tiposMuestras.map((tipo) => (
                    <SelectItem key={tipo.id} value={tipo.id}>
                      {tipo.nombre}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {selectedTipo && (
              <div className="space-y-2">
                <Label>Muestra</Label>
                <Select
                  value={selectedMuestra}
                  onValueChange={setSelectedMuestra}
                >
                  <SelectTrigger data-testid="select-muestra">
                    <SelectValue placeholder="Seleccione muestra" />
                  </SelectTrigger>
                  <SelectContent>
                    {muestras.map((muestra) => (
                      <SelectItem key={muestra.id} value={muestra.id}>
                        {muestra.nombre} ({muestra.tipo_estudio})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            )}

            {selectedMuestra && tarifas.length > 0 && (
              <div className="space-y-2">
                <Label>Tarifa</Label>
                <Select
                  value={selectedTarifa}
                  onValueChange={setSelectedTarifa}
                >
                  <SelectTrigger data-testid="select-tarifa">
                    <SelectValue placeholder="Seleccione tarifa" />
                  </SelectTrigger>
                  <SelectContent>
                    {tarifas.map((tarifa) => (
                      <SelectItem key={tarifa.id} value={tarifa.id}>
                        {tarifa.nombre} - Bs. {tarifa.precio.toFixed(2)}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            )}

            {tarifaSeleccionada && tarifaSeleccionada.monto_descuento > 0 && (
              <div className="flex items-center space-x-2 p-3 bg-amber-50 border border-amber-200 rounded-lg">
                <input
                  type="checkbox"
                  id="descuento"
                  data-testid="checkbox-descuento"
                  checked={aplicarDescuento}
                  onChange={(e) => setAplicarDescuento(e.target.checked)}
                  className="rounded"
                />
                <Label htmlFor="descuento" className="cursor-pointer">
                  {tarifaSeleccionada.nombre_descuento} - Descuento: Bs.{" "}
                  {tarifaSeleccionada.monto_descuento.toFixed(2)}
                </Label>
              </div>
            )}

            {tarifaSeleccionada && (
              <div className="space-y-2">
                <Label>Cantidad de Muestras</Label>
                <Input
                  type="number"
                  min="1"
                  value={cantidad}
                  onChange={(e) =>
                    setCantidad(Math.max(1, parseInt(e.target.value) || 1))
                  }
                  data-testid="input-cantidad"
                />
              </div>
            )}

            {tarifaSeleccionada && (
              <div className="p-4 bg-primary-50 border border-primary-200 rounded-lg">
                <p className="text-sm font-medium text-slate-700">Total:</p>
                <p className="text-2xl font-bold text-primary-700">
                  Bs.{" "}
                  {(
                    cantidad * tarifaSeleccionada.precio -
                    (aplicarDescuento && tarifaSeleccionada.monto_descuento > 0
                      ? tarifaSeleccionada.monto_descuento
                      : 0)
                  ).toFixed(2)}
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  {cantidad} x Bs. {tarifaSeleccionada.precio.toFixed(2)}
                  {aplicarDescuento && tarifaSeleccionada.monto_descuento > 0
                    ? ` - Bs. ${tarifaSeleccionada.monto_descuento.toFixed(2)} (desc.)`
                    : ""}
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Selección de Paciente */}
        <Card className="border-slate-200">
          <CardHeader>
            <CardTitle className="text-lg">Datos del Paciente</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Buscar Paciente (CI, Apellidos o Nombres)</Label>
              <div className="flex gap-2" ref={pacienteRef}>
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                  <Input
                    placeholder="Escriba CI, apellido o nombre..."
                    value={searchPaciente}
                    onChange={(e) => handleSearchPaciente(e.target.value)}
                    onFocus={() => {
                      if (filteredPacientes.length > 0 && !selectedPaciente)
                        setShowPacienteDropdown(true);
                    }}
                    className="pl-9 pr-8"
                    data-testid="search-paciente-recepcion"
                  />
                  {searchPaciente && (
                    <button
                      type="button"
                      onClick={handleClearPaciente}
                      className="absolute right-2 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                      data-testid="clear-paciente-button"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  )}
                  {showPacienteDropdown && filteredPacientes.length > 0 && (
                    <div
                      className="absolute z-50 top-full left-0 right-0 mt-1 max-h-60 overflow-auto rounded-lg border border-slate-200 bg-white shadow-lg"
                      data-testid="paciente-dropdown"
                    >
                      {filteredPacientes.map((p) => (
                        <button
                          key={p.ci}
                          type="button"
                          onClick={() => handleSelectPaciente(p)}
                          className="w-full text-left px-3 py-2.5 hover:bg-sky-50 border-b border-slate-100 last:border-b-0 transition-colors"
                          data-testid={`paciente-option-${p.ci}`}
                        >
                          <span className="text-sm font-medium text-slate-900">
                            {p.ci}
                          </span>
                          <span className="text-sm text-slate-500"> — </span>
                          <span className="text-sm text-slate-700">
                            {p.apellido_paterno} {p.apellido_materno}{" "}
                            {p.nombres}
                          </span>
                        </button>
                      ))}
                    </div>
                  )}
                  {showPacienteDropdown &&
                    filteredPacientes.length === 0 &&
                    searchPaciente.length >= 2 && (
                      <div
                        className="absolute z-50 top-full left-0 right-0 mt-1 rounded-lg border border-slate-200 bg-white shadow-lg p-3 text-center text-sm text-slate-500"
                        data-testid="paciente-no-results"
                      >
                        No se encontraron pacientes
                      </div>
                    )}
                </div>
                <Button
                  onClick={() => setOpenNuevoPaciente(true)}
                  data-testid="add-nuevo-paciente-button"
                  className="bg-primary-600 hover:bg-primary-700"
                  type="button"
                >
                  <Plus className="h-4 w-4" />
                </Button>
              </div>
            </div>

            {pacienteData && (
              <div className="p-4 bg-slate-50 border border-slate-200 rounded-lg space-y-2">
                <div className="flex justify-between items-start">
                  <div>
                    <p className="text-sm font-medium text-slate-900">
                      {pacienteData.nombres} {pacienteData.apellido_paterno}{" "}
                      {pacienteData.apellido_materno}
                    </p>
                    <p className="text-xs text-slate-600">
                      CI: {pacienteData.ci}
                    </p>
                    <p className="text-xs text-slate-600">
                      Sexo: {pacienteData.sexo}
                    </p>
                    <p className="text-xs text-slate-600">
                      Edad: {calcularEdad(pacienteData.fecha_nacimiento)} años
                    </p>
                    <p className="text-xs text-slate-600">
                      Tel: {pacienteData.telefono}
                    </p>
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setNuevoTelefono(pacienteData.telefono);
                      setOpenTelefono(true);
                    }}
                    data-testid="update-telefono-button"
                  >
                    <Phone className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            )}

            <div className="space-y-2">
              <Label>Fecha</Label>
              <Input
                type="date"
                value={fecha}
                onChange={(e) => setFecha(e.target.value)}
                data-testid="fecha-estudio-input"
              />
            </div>

            <div className="space-y-2">
              <Label>Médico Solicitante</Label>
              <Input
                placeholder="Nombre del médico"
                value={medicoSolicitante}
                onChange={(e) => setMedicoSolicitante(e.target.value)}
                data-testid="medico-solicitante-input"
              />
            </div>

            <div className="space-y-2">
              <Label>Centro de Salud</Label>
              <Select value={centroSalud} onValueChange={setCentroSalud}>
                <SelectTrigger data-testid="select-centro-salud">
                  <SelectValue placeholder="Seleccione centro" />
                </SelectTrigger>
                <SelectContent>
                  {centrosSalud.map((centro) => (
                    <SelectItem key={centro.id} value={centro.id}>
                      {centro.nombre}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Cod. Centro Salud (Factura)</Label>
              <Input
                placeholder="Ingrese codigo de factura"
                value={codFacturaCentro}
                onChange={(e) => setCodFacturaCentro(e.target.value)}
                data-testid="cod-factura-centro-input"
              />
            </div>

            <Button
              onClick={handleRegistrarEstudio}
              data-testid="registrar-estudio-button"
              className="w-full bg-primary-600 hover:bg-primary-700"
            >
              Registrar Estudio
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Dialog Nuevo Paciente */}
      <Dialog open={openNuevoPaciente} onOpenChange={setOpenNuevoPaciente}>
        <DialogContent
          className="sm:max-w-[600px]"
          data-testid="nuevo-paciente-dialog"
        >
          <DialogHeader>
            <DialogTitle>Registrar Nuevo Paciente</DialogTitle>
            <DialogDescription>
              Complete los datos del nuevo paciente.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSubmitNuevoPaciente} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>CI</Label>
                <Input
                  value={formPaciente.ci}
                  onChange={(e) =>
                    setFormPaciente({ ...formPaciente, ci: e.target.value })
                  }
                  data-testid="nuevo-paciente-ci"
                  required
                />
              </div>
              <div className="space-y-2">
                <Label>Fecha de Nacimiento</Label>
                <Input
                  type="date"
                  value={formPaciente.fecha_nacimiento}
                  onChange={(e) =>
                    setFormPaciente({
                      ...formPaciente,
                      fecha_nacimiento: e.target.value,
                    })
                  }
                  data-testid="nuevo-paciente-fecha"
                  required
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Apellido Paterno</Label>
                <Input
                  value={formPaciente.apellido_paterno}
                  onChange={(e) =>
                    setFormPaciente({
                      ...formPaciente,
                      apellido_paterno: e.target.value,
                    })
                  }
                  required
                />
              </div>
              <div className="space-y-2">
                <Label>Apellido Materno</Label>
                <Input
                  value={formPaciente.apellido_materno}
                  onChange={(e) =>
                    setFormPaciente({
                      ...formPaciente,
                      apellido_materno: e.target.value,
                    })
                  }
                  required
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label>Nombres</Label>
              <Input
                value={formPaciente.nombres}
                onChange={(e) =>
                  setFormPaciente({ ...formPaciente, nombres: e.target.value })
                }
                required
              />
            </div>
            <div className="space-y-2">
              <Label>Sexo</Label>
              <select
                className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2"
                value={formPaciente.sexo}
                onChange={(e) =>
                  setFormPaciente({ ...formPaciente, sexo: e.target.value })
                }
              >
                <option value="Masculino">Masculino</option>
                <option value="Femenino">Femenino</option>
              </select>
            </div>
            <div className="space-y-2">
              <Label>Dirección</Label>
              <Input
                value={formPaciente.direccion}
                onChange={(e) =>
                  setFormPaciente({
                    ...formPaciente,
                    direccion: e.target.value,
                  })
                }
                required
              />
            </div>
            <div className="space-y-2">
              <Label>Teléfono</Label>
              <Input
                value={formPaciente.telefono}
                onChange={(e) =>
                  setFormPaciente({ ...formPaciente, telefono: e.target.value })
                }
                required
              />
            </div>
            <div className="flex gap-2 justify-end">
              <Button
                type="button"
                variant="outline"
                onClick={() => setOpenNuevoPaciente(false)}
              >
                Cancelar
              </Button>
              <Button
                type="submit"
                data-testid="submit-nuevo-paciente"
                className="bg-primary-600 hover:bg-primary-700"
              >
                Registrar
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>

      {/* Dialog Actualizar Teléfono */}
      <Dialog open={openTelefono} onOpenChange={setOpenTelefono}>
        <DialogContent data-testid="telefono-dialog">
          <DialogHeader>
            <DialogTitle>Actualizar Teléfono</DialogTitle>
            <DialogDescription>
              Ingrese el nuevo número de teléfono.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Nuevo Teléfono</Label>
              <Input
                value={nuevoTelefono}
                onChange={(e) => setNuevoTelefono(e.target.value)}
                data-testid="nuevo-telefono-input"
              />
            </div>
            <div className="flex gap-2 justify-end">
              <Button variant="outline" onClick={() => setOpenTelefono(false)}>
                Cancelar
              </Button>
              <Button
                onClick={handleActualizarTelefono}
                data-testid="submit-telefono"
                className="bg-primary-600 hover:bg-primary-700"
              >
                Actualizar
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};
