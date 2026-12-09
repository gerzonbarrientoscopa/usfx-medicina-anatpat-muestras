import React, { useEffect, useState } from "react";
import { apiClient } from "@/lib/api";
import { DataTable } from "@/components/DataTable";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
  DialogDescription,
} from "@/components/ui/dialog";
import { useConfirmacion } from "@/contexts/ConfirmacionContext";
import { toast } from "sonner";
import { Plus, ChevronLeft } from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export const TiposMuestrasPage = () => {
  const confirmar = useConfirmacion();
  const [tiposMuestras, setTiposMuestras] = useState([]);
  const [muestras, setMuestras] = useState([]);
  const [tarifas, setTarifas] = useState([]);
  const [selectedTipo, setSelectedTipo] = useState(null);
  const [selectedMuestra, setSelectedMuestra] = useState(null);
  const [openTipo, setOpenTipo] = useState(false);
  const [openMuestra, setOpenMuestra] = useState(false);
  const [openTarifa, setOpenTarifa] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [formTipo, setFormTipo] = useState({ id: "", numero: 0, nombre: "" });
  const [formMuestra, setFormMuestra] = useState({
    id: "",
    numero: 0,
    nombre: "",
    tipo_muestra_codigo: "",
    tipo_estudio: "Citologia",
  });
  const [formTarifa, setFormTarifa] = useState({
    id: "",
    nombre: "",
    precio: 0,
    nombre_descuento: "",
    monto_descuento: 0,
    muestra_codigo: "",
    vigente: true,
  });
  const [activeTab, setActiveTab] = useState("tipos");

  useEffect(() => {
    fetchTiposMuestras();
  }, []);

  useEffect(() => {
    if (selectedTipo) {
      fetchMuestras(selectedTipo.id);
    }
  }, [selectedTipo]);

  useEffect(() => {
    if (selectedMuestra) {
      fetchTarifas(selectedMuestra.id);
    }
  }, [selectedMuestra]);

  const fetchTiposMuestras = async () => {
    try {
      const response = await apiClient.get("/tipos-muestras");
      setTiposMuestras(response.data);
    } catch (error) {
      toast.error("Error al cargar tipos de muestras");
    }
  };

  const fetchMuestras = async (tipoId) => {
    try {
      const response = await apiClient.get(
        `/muestras?tipo_muestra_id=${tipoId}`,
      );
      setMuestras(response.data);
    } catch (error) {
      toast.error("Error al cargar muestras");
    }
  };

  const fetchTarifas = async (muestraId) => {
    try {
      const response = await apiClient.get(`/tarifas?muestra_id=${muestraId}`);
      setTarifas(response.data);
    } catch (error) {
      toast.error("Error al cargar tarifas");
    }
  };

  const handleSubmitTipo = async (e) => {
    e.preventDefault();
    try {
      if (editingItem) {
        await apiClient.put(`/tipos-muestras/${editingItem.id}`, formTipo);
        toast.success("Tipo de muestra actualizado.");
      } else {
        await apiClient.post("/tipos-muestras", formTipo);
        toast.success("Tipo de muestra creado.");
      }
      fetchTiposMuestras();
      setOpenTipo(false);
      setEditingItem(null);
      setFormTipo({ numero: 0, nombre: "" });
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
        toast.error("Error al guardar los cambios.");
      }
    }
  };

  const handleSubmitMuestra = async (e) => {
    e.preventDefault();
    try {
      const data = { ...formMuestra, tipo_muestra_id: selectedTipo.id };
      if (editingItem) {
        await apiClient.put(`/muestras/${editingItem.id}`, data);
        toast.success("Muestra actualizada.");
      } else {
        await apiClient.post("/muestras", data);
        toast.success("Muestra creada.");
      }
      fetchMuestras(selectedTipo.id);
      setOpenMuestra(false);
      setEditingItem(null);
      setFormMuestra({
        numero: 0,
        nombre: "",
        tipo_muestra_id: "",
        tipo_estudio: "Citologia",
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
        toast.error("Error al guardar los cambios.");
      }
    }
  };

  const handleSubmitTarifa = async (e) => {
    e.preventDefault();
    try {
      const data = { ...formTarifa, muestra_id: selectedMuestra.id };
      if (editingItem) {
        await apiClient.put(`/tarifas/${editingItem.id}`, data);
        toast.success("Tarifa actualizada");
      } else {
        await apiClient.post("/tarifas", data);
        toast.success("Tarifa creada");
      }
      fetchTarifas(selectedMuestra.id);
      setOpenTarifa(false);
      setEditingItem(null);
      setFormTarifa({
        nombre: "",
        precio: 0,
        nombre_descuento: "",
        monto_descuento: 0,
        muestra_codigo: "",
        vigente: true,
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
        toast.error("Error al guardar los cambios.");
      }
    }
  };

  const handleDeleteTipo = async (tipo) => {
    const confirmado = await confirmar({
      titulo: "Eliminar tipo de muestra",
      descripcion: "Se eliminará el tipo de muestra. Esta acción no se puede deshacer.",
      textoConfirmar: "Eliminar",
      destructiva: true,
    });
    if (!confirmado) return;
    try {
      await apiClient.delete(`/tipos-muestras/${tipo.id}`);
      toast.success("Tipo de muestra eliminado.");
      fetchTiposMuestras();
      if (selectedTipo?.id === tipo.id) {
        setSelectedTipo(null);
        setActiveTab("tipos");
      }
    } catch (error) {
      toast.error("Error al eliminar.");
    }
  };

  const handleDeleteMuestra = async (muestra) => {
    const confirmado = await confirmar({
      titulo: "Eliminar muestra",
      descripcion: "Se eliminará la muestra. Esta acción no se puede deshacer.",
      textoConfirmar: "Eliminar",
      destructiva: true,
    });
    if (!confirmado) return;
    try {
      await apiClient.delete(`/muestras/${muestra.id}`);
      toast.success("Muestra eliminada.");
      fetchMuestras(selectedTipo.id);
      if (selectedMuestra?.id === muestra.id) {
        setSelectedMuestra(null);
      }
    } catch (error) {
      toast.error("Error al eliminar.");
    }
  };

  const handleDeleteTarifa = async (tarifa) => {
    const confirmado = await confirmar({
      titulo: "Eliminar tarifa",
      descripcion: "Se eliminará la tarifa. Esta acción no se puede deshacer.",
      textoConfirmar: "Eliminar",
      destructiva: true,
    });
    if (!confirmado) return;
    try {
      await apiClient.delete(`/tarifas/${tarifa.id}`);
      toast.success("Tarifa eliminada.");
      fetchTarifas(selectedMuestra.id);
    } catch (error) {
      toast.error("Error al eliminar");
    }
  };

  const handleViewMuestras = (tipo) => {
    setSelectedTipo(tipo);
    setActiveTab("muestras");
  };

  const handleViewTarifas = (muestra) => {
    setSelectedMuestra(muestra);
    setActiveTab("tarifas");
  };

  return (
    <div className="space-y-6" data-testid="tipos-muestras-page">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Tipos de Muestras</h1>
        <p className="text-slate-600 mt-1">
          Gestión jerárquica: Tipos → Muestras → Tarifas
        </p>
      </div>

      <Tabs
        value={activeTab}
        onValueChange={(tab) => {
          if (tab === "tipos") {
            setSelectedTipo(null);
            setSelectedMuestra(null);
          } else if (tab === "muestras") {
            setSelectedMuestra(null);
          }
          setActiveTab(tab);
        }}
        className="space-y-4"
      >
        <TabsList data-testid="tabs-list">
          <TabsTrigger value="tipos" data-testid="tab-tipos">
            Tipos de Muestras
          </TabsTrigger>
          {selectedTipo && (
            <TabsTrigger value="muestras" data-testid="tab-muestras">
              Muestras ({selectedTipo.nombre})
            </TabsTrigger>
          )}
          {selectedMuestra && (
            <TabsTrigger value="tarifas" data-testid="tab-tarifas">
              Tarifas ({selectedMuestra.nombre})
            </TabsTrigger>
          )}
        </TabsList>

        <TabsContent value="tipos" className="space-y-4">
          <div className="flex justify-end">
            <Dialog
              open={openTipo}
              onOpenChange={(open) => {
                setOpenTipo(open);
                if (!open) {
                  setEditingItem(null);
                  setFormTipo({ numero: 0, nombre: "" });
                }
              }}
            >
              <DialogTrigger asChild>
                <Button
                  className="bg-primary-600 hover:bg-primary-700"
                  data-testid="add-tipo-button"
                >
                  <Plus className="mr-2 h-4 w-4" />
                  Nuevo Tipo
                </Button>
              </DialogTrigger>
              <DialogContent data-testid="tipo-dialog">
                <DialogHeader>
                  <DialogTitle>
                    {editingItem ? "Editar" : "Nuevo"} Tipo de Muestra
                  </DialogTitle>
                  <DialogDescription>
                    Complete los campos para{" "}
                    {editingItem ? "actualizar" : "crear"} un tipo de muestra.
                  </DialogDescription>
                </DialogHeader>
                <form onSubmit={handleSubmitTipo} className="space-y-4">
                  <div className="space-y-2">
                    <Label>Número</Label>
                    <Input
                      type="number"
                      value={formTipo.numero}
                      onChange={(e) =>
                        setFormTipo({
                          ...formTipo,
                          numero: parseInt(e.target.value),
                        })
                      }
                      required
                      data-testid="tipo-numero-input"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Nombre</Label>
                    <Input
                      value={formTipo.nombre}
                      onChange={(e) =>
                        setFormTipo({ ...formTipo, nombre: e.target.value })
                      }
                      required
                      data-testid="tipo-nombre-input"
                    />
                  </div>
                  <Button
                    type="submit"
                    className="w-full bg-primary-600 hover:bg-primary-700"
                    data-testid="tipo-submit-button"
                  >
                    Guardar
                  </Button>
                </form>
              </DialogContent>
            </Dialog>
          </div>
          <DataTable
            columns={[
              { header: "Código", accessor: "id" },
              { header: "Número", accessor: "numero" },
              { header: "Nombre", accessor: "nombre" },
            ]}
            data={tiposMuestras}
            onView={handleViewMuestras}
            viewLabel="Ver Muestras"
            onEdit={(tipo) => {
              setEditingItem(tipo);
              setFormTipo(tipo);
              setSelectedTipo(tipo);
              setOpenTipo(true);
            }}
            onDelete={handleDeleteTipo}
          />
          {tiposMuestras.length > 0 && !selectedTipo && (
            <div
              className="bg-sky-50 border border-sky-200 rounded-lg p-4"
              data-testid="hint-message"
            >
              <p className="text-sm text-slate-700">
                Haga clic en "Ver Muestras" para navegar a las muestras
                asociadas de un tipo.
              </p>
            </div>
          )}
        </TabsContent>

        <TabsContent value="muestras" className="space-y-4">
          {selectedTipo && (
            <>
              <div className="flex justify-between items-center">
                <Button
                  variant="outline"
                  onClick={() => {
                    setSelectedTipo(null);
                    setSelectedMuestra(null);
                    setActiveTab("tipos");
                  }}
                  data-testid="back-to-tipos"
                >
                  <ChevronLeft className="mr-2 h-4 w-4" />
                  Volver a Tipos
                </Button>
                <Dialog
                  open={openMuestra}
                  onOpenChange={(open) => {
                    setOpenMuestra(open);
                    if (!open) {
                      setEditingItem(null);
                      setFormMuestra({
                        numero: 0,
                        nombre: "",
                        tipo_muestra_id: "",
                        tipo_estudio: "Citologia",
                      });
                    }
                  }}
                >
                  <DialogTrigger asChild>
                    <Button
                      className="bg-primary-600 hover:bg-primary-700"
                      data-testid="add-muestra-button"
                    >
                      <Plus className="mr-2 h-4 w-4" />
                      Nueva Muestra
                    </Button>
                  </DialogTrigger>
                  <DialogContent data-testid="muestra-dialog">
                    <DialogHeader>
                      <DialogTitle>
                        {editingItem ? "Editar" : "Nueva"} Muestra
                      </DialogTitle>
                      <DialogDescription>
                        Complete los campos para{" "}
                        {editingItem ? "actualizar" : "crear"} una muestra.
                      </DialogDescription>
                    </DialogHeader>
                    <form onSubmit={handleSubmitMuestra} className="space-y-4">
                      <div className="space-y-2">
                        <Label>Número</Label>
                        <Input
                          type="number"
                          value={formMuestra.numero}
                          onChange={(e) =>
                            setFormMuestra({
                              ...formMuestra,
                              numero: parseInt(e.target.value),
                            })
                          }
                          required
                          data-testid="muestra-numero-input"
                        />
                      </div>
                      <div className="space-y-2">
                        <Label>Nombre</Label>
                        <Input
                          value={formMuestra.nombre}
                          onChange={(e) =>
                            setFormMuestra({
                              ...formMuestra,
                              nombre: e.target.value,
                            })
                          }
                          required
                          data-testid="muestra-nombre-input"
                        />
                      </div>
                      <div className="space-y-2">
                        <Label>Tipo de Estudio</Label>
                        <select
                          className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                          value={formMuestra.tipo_estudio}
                          onChange={(e) =>
                            setFormMuestra({
                              ...formMuestra,
                              tipo_estudio: e.target.value,
                            })
                          }
                          data-testid="muestra-tipo-estudio-select"
                        >
                          <option value="Citologia">Citología</option>
                          <option value="Biopsia">Biopsia</option>
                        </select>
                      </div>
                      <Button
                        type="submit"
                        className="w-full bg-primary-600 hover:bg-primary-700"
                        data-testid="muestra-submit-button"
                      >
                        Guardar
                      </Button>
                    </form>
                  </DialogContent>
                </Dialog>
              </div>
              <DataTable
                columns={[
                  { header: "Código", accessor: "id" },
                  { header: "Número", accessor: "numero" },
                  { header: "Nombre", accessor: "nombre" },
                  { header: "Tipo Estudio", accessor: "tipo_estudio" },
                ]}
                data={muestras}
                onView={handleViewTarifas}
                viewLabel="Ver Tarifas"
                onEdit={(muestra) => {
                  setEditingItem(muestra);
                  setFormMuestra(muestra);
                  setSelectedMuestra(muestra);
                  setOpenMuestra(true);
                }}
                onDelete={handleDeleteMuestra}
              />
            </>
          )}
        </TabsContent>

        <TabsContent value="tarifas" className="space-y-4">
          {selectedMuestra && (
            <>
              <div className="flex justify-between items-center">
                <Button
                  variant="outline"
                  onClick={() => {
                    setSelectedMuestra(null);
                    setActiveTab("muestras");
                  }}
                  data-testid="back-to-muestras"
                >
                  <ChevronLeft className="mr-2 h-4 w-4" />
                  Volver a Muestras
                </Button>
                <Dialog
                  open={openTarifa}
                  onOpenChange={(open) => {
                    setOpenTarifa(open);
                    if (!open) {
                      setEditingItem(null);
                      setFormTarifa({
                        nombre: "",
                        precio: 0,
                        nombre_descuento: "",
                        monto_descuento: 0,
                        muestra_id: "",
                        vigente: true,
                      });
                    }
                  }}
                >
                  <DialogTrigger asChild>
                    <Button
                      className="bg-primary-600 hover:bg-primary-700"
                      data-testid="add-tarifa-button"
                    >
                      <Plus className="mr-2 h-4 w-4" />
                      Nueva Tarifa
                    </Button>
                  </DialogTrigger>
                  <DialogContent data-testid="tarifa-dialog">
                    <DialogHeader>
                      <DialogTitle>
                        {editingItem ? "Editar" : "Nueva"} Tarifa
                      </DialogTitle>
                      <DialogDescription>
                        Complete los campos para{" "}
                        {editingItem ? "actualizar" : "crear"} una tarifa.
                      </DialogDescription>
                    </DialogHeader>
                    <form onSubmit={handleSubmitTarifa} className="space-y-4">
                      <div className="space-y-2">
                        <Label>Nombre</Label>
                        <Input
                          value={formTarifa.nombre}
                          onChange={(e) =>
                            setFormTarifa({
                              ...formTarifa,
                              nombre: e.target.value,
                            })
                          }
                          required
                          data-testid="tarifa-nombre-input"
                        />
                      </div>
                      <div className="space-y-2">
                        <Label>Precio</Label>
                        <Input
                          type="number"
                          step="0.01"
                          value={formTarifa.precio}
                          onChange={(e) =>
                            setFormTarifa({
                              ...formTarifa,
                              precio: parseFloat(e.target.value),
                            })
                          }
                          required
                          data-testid="tarifa-precio-input"
                        />
                      </div>
                      <div className="space-y-2">
                        <Label>Nombre Descuento</Label>
                        <Input
                          value={formTarifa.nombre_descuento}
                          onChange={(e) =>
                            setFormTarifa({
                              ...formTarifa,
                              nombre_descuento: e.target.value,
                            })
                          }
                          data-testid="tarifa-descuento-nombre-input"
                        />
                      </div>
                      <div className="space-y-2">
                        <Label>Monto Descuento</Label>
                        <Input
                          type="number"
                          step="0.01"
                          value={formTarifa.monto_descuento}
                          onChange={(e) =>
                            setFormTarifa({
                              ...formTarifa,
                              monto_descuento: parseFloat(e.target.value),
                            })
                          }
                          data-testid="tarifa-descuento-monto-input"
                        />
                      </div>
                      <div className="flex items-center space-x-2">
                        <input
                          type="checkbox"
                          id="vigente"
                          checked={formTarifa.vigente}
                          onChange={(e) =>
                            setFormTarifa({
                              ...formTarifa,
                              vigente: e.target.checked,
                            })
                          }
                          className="rounded"
                          data-testid="tarifa-vigente-checkbox"
                        />
                        <Label htmlFor="vigente">Vigente</Label>
                      </div>
                      <Button
                        type="submit"
                        className="w-full bg-primary-600 hover:bg-primary-700"
                        data-testid="tarifa-submit-button"
                      >
                        Guardar
                      </Button>
                    </form>
                  </DialogContent>
                </Dialog>
              </div>
              <DataTable
                columns={[
                  { header: "Código", accessor: "id" },
                  { header: "Nombre", accessor: "nombre" },
                  {
                    header: "Precio",
                    render: (row) => `Bs. ${row.precio.toFixed(2)}`,
                  },
                  { header: "Descuento", accessor: "nombre_descuento" },
                  {
                    header: "Monto Desc.",
                    render: (row) => `Bs. ${row.monto_descuento.toFixed(2)}`,
                  },
                  {
                    header: "Vigente",
                    render: (row) => (
                      <span
                        className={`px-2 py-1 rounded-full text-xs ${row.vigente ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-600"}`}
                      >
                        {row.vigente ? "Sí" : "No"}
                      </span>
                    ),
                  },
                ]}
                data={tarifas}
                onEdit={(tarifa) => {
                  setEditingItem(tarifa);
                  setFormTarifa(tarifa);
                  setOpenTarifa(true);
                }}
                onDelete={handleDeleteTarifa}
              />
            </>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
};
