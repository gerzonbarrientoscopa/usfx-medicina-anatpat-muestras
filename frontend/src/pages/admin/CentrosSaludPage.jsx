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

export const CentrosSaludPage = () => {
  const confirmar = useConfirmacion();
  const [centros, setCentros] = useState([]);
  const [open, setOpen] = useState(false);
  const [editingCentro, setEditingCentro] = useState(null);
  const [formData, setFormData] = useState({
    id: '',
    nombre: '',
    direccion: '',
    telefono: '',
    email: ''
  });

  useEffect(() => {
    fetchCentros();
  }, []);

  const fetchCentros = async () => {
    try {
      const response = await apiClient.get('/centros-salud');
      setCentros(response.data);
    } catch (error) {
      toast.error('Error al cargar centros de salud.');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const regexCorreo = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!regexCorreo.test(formData.email)) {
      toast.error("Por favor, ingresa un correo electrónico válido que incluya un punto en el dominio.");
      return;
    }
    try {
      if (editingCentro) {
        await apiClient.put(`/centros-salud/${editingCentro.id}`, formData);
        toast.success('Centro actualizado.');
      } else {
        await apiClient.post('/centros-salud', formData);
        toast.success('Centro creado.');
      }
      fetchCentros();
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

  const handleDelete = async (centro) => {
    const confirmado = await confirmar({
      titulo: 'Eliminar centro de salud',
      descripcion: 'Se eliminará el centro de salud. Esta acción no se puede deshacer.',
      textoConfirmar: 'Eliminar',
      destructiva: true,
    });
    if (!confirmado) return;
    try {
      await apiClient.delete(`/centros-salud/${centro.id}`);
      toast.success('Centro eliminado');
      fetchCentros();
    } catch (error) {
      toast.error('Error al eliminar.');
    }
  };

  const handleEdit = (centro) => {
    setEditingCentro(centro);
    setFormData(centro);
    setOpen(true);
  };

  const handleClose = () => {
    setOpen(false);
    setEditingCentro(null);
    setFormData({ nombre: '', direccion: '', telefono: '', email: '' });
  };

  const columns = [
    { header: 'Código', accessor: 'id' },
    { header: 'Nombre', accessor: 'nombre' },
    { header: 'Dirección', accessor: 'direccion' },
    { header: 'Teléfono', accessor: 'telefono' },
    { header: 'Email', accessor: 'email' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Centros de Salud</h1>
          <p className="text-slate-600 mt-1">Gestionar centros de salud</p>
        </div>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button className="bg-primary-600 hover:bg-primary-700" data-testid="add-centro-button">
              <Plus className="mr-2 h-4 w-4" />
              Nuevo Centro
            </Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-[500px]" data-testid="centro-dialog">
            <DialogHeader>
              <DialogTitle>{editingCentro ? 'Editar Centro de Salud' : 'Nuevo Centro de Salud'}</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="space-y-4">              
              <div className="space-y-2">
                <Label htmlFor="nombre">Nombre</Label>
                <Input
                  id="nombre"
                  data-testid="centro-nombre-input"
                  value={formData.nombre}
                  onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="direccion">Dirección</Label>
                <Input
                  id="direccion"
                  data-testid="centro-direccion-input"
                  value={formData.direccion}
                  onChange={(e) => setFormData({ ...formData, direccion: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="telefono">Teléfono</Label>
                <Input
                  id="telefono"
                  data-testid="centro-telefono-input"
                  value={formData.telefono}
                  onChange={(e) => setFormData({ ...formData, telefono: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  data-testid="centro-email-input"
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  required
                />
              </div>
              <div className="flex gap-2 justify-end">
                <Button type="button" variant="outline" onClick={handleClose}>
                  Cancelar
                </Button>
                <Button type="submit" data-testid="centro-submit-button" className="bg-primary-600 hover:bg-primary-700">
                  {editingCentro ? 'Actualizar' : 'Crear'}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>
      <div className="[&_th:last-child]:whitespace-nowrap [&_td:last-child]:whitespace-nowrap [&_td:last-child>div]:flex [&_td:last-child>div]:flex-row [&_td:last-child>div]:flex-nowrap [&_td:last-child>div]:gap-2">
        <DataTable
          columns={columns}
          data={centros}
          onEdit={handleEdit}
          onDelete={handleDelete}
        />
      </div>
    </div>
  );
};
