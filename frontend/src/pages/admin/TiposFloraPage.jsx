import React, { useEffect, useState } from 'react';
import { apiClient } from '@/lib/api';
import { DataTable } from '@/components/DataTable';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { useConfirmacion } from '@/contexts/ConfirmacionContext';
import { toast } from 'sonner';
import { Plus } from 'lucide-react';

export const TiposFloraPage = () => {
  const confirmar = useConfirmacion();
  const [tipos, setTipos] = useState([]);
  const [open, setOpen] = useState(false);
  const [editingTipo, setEditingTipo] = useState(null);
  const [formData, setFormData] = useState({ tipo: '', vigente: true });

  useEffect(() => {
    fetchTipos();
  }, []);

  const fetchTipos = async () => {
    try {
      const response = await apiClient.get('/tipos-flora');
      setTipos(response.data);
    } catch (error) {
      toast.error('Error al cargar tipos de flora');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingTipo) {
        await apiClient.put(`/tipos-flora/${editingTipo.id}`, formData);
        toast.success('Tipo Flora actualizado.');
      } else {
        await apiClient.post('/tipos-flora', formData);
        toast.success('Tipo Flora creado.');
      }
      fetchTipos();
      handleClose();
    } catch (error) {
      const serverDetail = error.response?.data?.detail;
      if (Array.isArray(serverDetail)) {
        const primerError = serverDetail[0];
        const campo = primerError.loc ? primerError.loc[primerError.loc.length - 1] : 'campo';
        toast.error(`Error en '${campo}': ${primerError.msg}`);
      }
      else if (typeof serverDetail === 'string') {
        toast.error(serverDetail);
      }
      else {
        toast.error('Error al guardar los cambios.');
      }
    }
  };

  const handleDelete = async (tipo) => {
    const confirmado = await confirmar({
      titulo: 'Eliminar tipo de flora',
      descripcion: 'Se eliminará el tipo de flora. Esta acción no se puede deshacer.',
      textoConfirmar: 'Eliminar',
      destructiva: true,
    });
    if (!confirmado) return;
    try {
      await apiClient.delete(`/tipos-flora/${tipo.id}`);
      toast.success('Tipo de flora eliminado.');
      fetchTipos();
    } catch (error) {
      toast.error('Error al eliminar.');
    }
  };

  const handleEdit = (tipo) => {
    setEditingTipo(tipo);
    setFormData(tipo);
    setOpen(true);
  };

  const handleClose = () => {
    setOpen(false);
    setEditingTipo(null);
    setFormData({ tipo: '', vigente: true });
  };

  const columns = [
    { header: 'Código', accessor: 'id' },
    { header: 'Tipo', accessor: 'tipo' },
    {
      header: 'Vigente',
      render: (row) => (
        <span className={`px-2 py-1 rounded-full text-xs ${row.vigente ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100 text-slate-600'}`}>
          {row.vigente ? 'Sí' : 'No'}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">
            Tipos de Flora Microbiana
          </h1>
          <p className="text-slate-600 mt-1">
            Gestionar tipos de flora microbiana
          </p>
        </div>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button
              className="bg-primary-600 hover:bg-primary-700"
              data-testid="add-flora-button"
            >
              <Plus className="mr-2 h-4 w-4" />
              Nuevo Tipo Flora
            </Button>
          </DialogTrigger>
          <DialogContent
            className="sm:max-w-[500px]"
            data-testid="flora-dialog"
          >
            <DialogHeader>
              <DialogTitle>
                {editingTipo ? "Editar Tipo" : "Nuevo Tipo de Flora"}
              </DialogTitle>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="tipo">Tipo</Label>
                <Input
                  id="tipo"
                  data-testid="flora-tipo-input"
                  value={formData.tipo}
                  onChange={(e) =>
                    setFormData({ ...formData, tipo: e.target.value })
                  }
                  required
                />
              </div>
              <div className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  id="vigente"
                  data-testid="flora-vigente-checkbox"
                  checked={formData.vigente}
                  onChange={(e) =>
                    setFormData({ ...formData, vigente: e.target.checked })
                  }
                  className="rounded"
                />
                <Label htmlFor="vigente">Vigente</Label>
              </div>
              <div className="flex gap-2 justify-end">
                <Button type="button" variant="outline" onClick={handleClose}>
                  Cancelar
                </Button>
                <Button
                  type="submit"
                  data-testid="flora-submit-button"
                  className="bg-primary-600 hover:bg-primary-700"
                >
                  {editingTipo ? "Actualizar" : "Crear"}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      <div className="[&_th:last-child]:whitespace-nowrap [&_td:last-child]:whitespace-nowrap [&_td:last-child>div]:flex [&_td:last-child>div]:flex-row [&_td:last-child>div]:flex-nowrap [&_td:last-child>div]:gap-2">
        <DataTable
          columns={columns}
          data={tipos}
          onEdit={handleEdit}
          onDelete={handleDelete}
        />
      </div>
    </div>
  );
};
