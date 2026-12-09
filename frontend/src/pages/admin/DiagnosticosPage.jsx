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

export const DiagnosticosPage = () => {
  const confirmar = useConfirmacion();
  const [diagnosticos, setDiagnosticos] = useState([]);
  const [open, setOpen] = useState(false);
  const [editingDiag, setEditingDiag] = useState(null);
  const [formData, setFormData] = useState({ diagnostico: '', vigente: true });

  useEffect(() => {
    fetchDiagnosticos();
  }, []);

  const fetchDiagnosticos = async () => {
    try {
      const response = await apiClient.get('/diagnosticos');
      setDiagnosticos(response.data);
    } catch (error) {
      toast.error('Error al cargar diagnósticos');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingDiag) {
        await apiClient.put(`/diagnosticos/${editingDiag.id}`, formData);
        toast.success('Diagnóstico actualizado');
      } else {
        await apiClient.post('/diagnosticos', formData);
        toast.success('Diagnóstico creado');
      }
      fetchDiagnosticos();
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

  const handleDelete = async (diag) => {
    const confirmado = await confirmar({
      titulo: 'Eliminar diagnóstico',
      descripcion: 'Se eliminará el diagnóstico del catálogo. Esta acción no se puede deshacer.',
      textoConfirmar: 'Eliminar',
      destructiva: true,
    });
    if (!confirmado) return;
    try {
      await apiClient.delete(`/diagnosticos/${diag.id}`);
      toast.success('Diagnóstico eliminado');
      fetchDiagnosticos();
    } catch (error) {
      toast.error('Error al eliminar');
    }
  };

  const handleEdit = (diag) => {
    setEditingDiag(diag);
    setFormData(diag);
    setOpen(true);
  };

  const handleClose = () => {
    setOpen(false);
    setEditingDiag(null);
    setFormData({ diagnostico: '', vigente: true });
  };

  const columns = [
    { header: 'Código', accessor: 'id' },
    { header: 'Diagnóstico', accessor: 'diagnostico' },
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
          <h1 className="text-3xl font-bold text-slate-900">Diagnósticos</h1>
          <p className="text-slate-600 mt-1">Gestionar diagnósticos predefinidos</p>
        </div>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button className="bg-primary-600 hover:bg-primary-700" data-testid="add-diagnostico-button">
              <Plus className="mr-2 h-4 w-4" />
              Nuevo Diagnóstico
            </Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-[500px]" data-testid="diagnostico-dialog">
            <DialogHeader>
              <DialogTitle>{editingDiag ? 'Editar Diagnóstico' : 'Nuevo Diagnóstico'}</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="space-y-4">              
              <div className="space-y-2">
                <Label htmlFor="diagnostico">Diagnóstico</Label>
                <Input
                  id="diagnostico"
                  data-testid="diagnostico-texto-input"
                  value={formData.diagnostico}
                  onChange={(e) => setFormData({ ...formData, diagnostico: e.target.value })}
                  required
                />
              </div>
              <div className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  id="vigente"
                  data-testid="diagnostico-vigente-checkbox"
                  checked={formData.vigente}
                  onChange={(e) => setFormData({ ...formData, vigente: e.target.checked })}
                  className="rounded"
                />
                <Label htmlFor="vigente">Vigente</Label>
              </div>
              <div className="flex gap-2 justify-end">
                <Button type="button" variant="outline" onClick={handleClose}>
                  Cancelar
                </Button>
                <Button type="submit" data-testid="diagnostico-submit-button" className="bg-primary-600 hover:bg-primary-700">
                  {editingDiag ? 'Actualizar' : 'Crear'}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      <div className="[&_th:last-child]:whitespace-nowrap [&_td:last-child]:whitespace-nowrap [&_td:last-child>div]:flex [&_td:last-child>div]:flex-row [&_td:last-child>div]:flex-nowrap [&_td:last-child>div]:gap-2">
        <DataTable
          columns={columns}
          data={diagnosticos}
          onEdit={handleEdit}
          onDelete={handleDelete} />
      </div>
    </div>
  );
};
