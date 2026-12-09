import React, { useEffect, useState } from 'react';
import { apiClient } from '@/lib/api';
import { DataTable } from '@/components/DataTable';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { useConfirmacion } from '@/contexts/ConfirmacionContext';
import { toast } from 'sonner';
import { Plus, Search } from 'lucide-react';

export const PacientesPage = () => {
  const confirmar = useConfirmacion();
  const [pacientes, setPacientes] = useState([]);
  const [open, setOpen] = useState(false);
  const [editingPaciente, setEditingPaciente] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [formData, setFormData] = useState({
    ci: '',
    apellido_paterno: '',
    apellido_materno: '',
    nombres: '',
    sexo: 'Masculino',
    fecha_nacimiento: '',
    direccion: '',
    telefono: ''
  });

  useEffect(() => {
    fetchPacientes();
  }, []);

  const fetchPacientes = async (search = '') => {
    try {
      const url = search ? `/pacientes?search=${search}` : '/pacientes';
      const response = await apiClient.get(url);
      setPacientes(response.data);
    } catch (error) {
      toast.error('Error al cargar pacientes');
    }
  };

  const handleSearch = () => {
    fetchPacientes(searchTerm);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingPaciente) {
        await apiClient.put(`/pacientes/${editingPaciente.ci}`, formData);
        toast.success('Paciente actualizado');
      } else {
        await apiClient.post('/pacientes', formData);
        toast.success('Paciente creado');
      }
      fetchPacientes();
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

  const handleDelete = async (paciente) => {
    const confirmado = await confirmar({
      titulo: 'Eliminar paciente',
      descripcion: 'Se eliminará el registro del paciente. Esta acción no se puede deshacer.',
      textoConfirmar: 'Eliminar paciente',
      destructiva: true,
    });
    if (!confirmado) return;
    try {
      await apiClient.delete(`/pacientes/${paciente.ci}`);
      toast.success('Paciente eliminado');
      fetchPacientes();
    } catch (error) {
      toast.error('Error al eliminar');
    }
  };

  const handleEdit = (paciente) => {
    setEditingPaciente(paciente);
    setFormData(paciente);
    setOpen(true);
  };

  const handleClose = () => {
    setOpen(false);
    setEditingPaciente(null);
    setFormData({ ci: '', apellido_paterno: '', apellido_materno: '', nombres: '', sexo: 'Masculino', fecha_nacimiento: '', direccion: '', telefono: '' });
  };

  const columns = [
    { header: 'CI', accessor: 'ci' },
    { header: 'Apellido Paterno', accessor: 'apellido_paterno' },
    { header: 'Apellido Materno', accessor: 'apellido_materno' },
    { header: 'Nombres', accessor: 'nombres' },
    { header: 'Sexo', accessor: 'sexo' },
    { header: 'Fecha Nac.', accessor: 'fecha_nacimiento' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Pacientes</h1>
          <p className="text-slate-600 mt-1">Gestionar pacientes</p>
        </div>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button className="bg-primary-600 hover:bg-primary-700" data-testid="add-paciente-button">
              <Plus className="mr-2 h-4 w-4" />
              Nuevo Paciente
            </Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-[600px]" data-testid="paciente-dialog">
            <DialogHeader>
              <DialogTitle>{editingPaciente ? 'Editar Paciente' : 'Nuevo Paciente'}</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="ci">CI</Label>
                  <Input
                    id="ci"
                    data-testid="paciente-ci-input"
                    value={formData.ci}
                    onChange={(e) => setFormData({ ...formData, ci: e.target.value })}
                    disabled={!!editingPaciente}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="fecha_nacimiento">Fecha de Nacimiento</Label>
                  <Input
                    id="fecha_nacimiento"
                    data-testid="paciente-fecha-input"
                    type="date"
                    value={formData.fecha_nacimiento}
                    onChange={(e) => setFormData({ ...formData, fecha_nacimiento: e.target.value })}
                    required
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="apellido_paterno">Apellido Paterno</Label>
                  <Input
                    id="apellido_paterno"
                    data-testid="paciente-ap-paterno-input"
                    value={formData.apellido_paterno}
                    onChange={(e) => setFormData({ ...formData, apellido_paterno: e.target.value })}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="apellido_materno">Apellido Materno</Label>
                  <Input
                    id="apellido_materno"
                    data-testid="paciente-ap-materno-input"
                    value={formData.apellido_materno}
                    onChange={(e) => setFormData({ ...formData, apellido_materno: e.target.value })}
                    required
                  />
                </div>
              </div>
              <div className="space-y-2">
                <Label htmlFor="nombres">Nombres</Label>
                <Input
                  id="nombres"
                  data-testid="paciente-nombres-input"
                  value={formData.nombres}
                  onChange={(e) => setFormData({ ...formData, nombres: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="sexo">Sexo</Label>
                <select
                  id="sexo"
                  data-testid="paciente-sexo-select"
                  className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2"
                  value={formData.sexo}
                  onChange={(e) => setFormData({ ...formData, sexo: e.target.value })}
                >
                  <option value="Masculino">Masculino</option>
                  <option value="Femenino">Femenino</option>
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="direccion">Dirección</Label>
                <Input
                  id="direccion"
                  data-testid="paciente-direccion-input"
                  value={formData.direccion}
                  onChange={(e) => setFormData({ ...formData, direccion: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="telefono">Teléfono</Label>
                <Input
                  id="telefono"
                  data-testid="paciente-telefono-input"
                  value={formData.telefono}
                  onChange={(e) => setFormData({ ...formData, telefono: e.target.value })}
                  required
                />
              </div>
              <div className="flex gap-2 justify-end">
                <Button type="button" variant="outline" onClick={handleClose}>
                  Cancelar
                </Button>
                <Button type="submit" data-testid="paciente-submit-button" className="bg-primary-600 hover:bg-primary-700">
                  {editingPaciente ? 'Actualizar' : 'Crear'}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      <div className="flex gap-2">
        <Input
          placeholder="Buscar por CI, nombres o apellidos..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
          data-testid="search-paciente-input"
          className="max-w-md"
        />
        <Button onClick={handleSearch} data-testid="search-paciente-button" className="bg-primary-600 hover:bg-primary-700">
          <Search className="h-4 w-4" />
        </Button>
      </div>
      <div className="[&_th:last-child]:whitespace-nowrap [&_td:last-child]:whitespace-nowrap [&_td:last-child>div]:flex [&_td:last-child>div]:flex-row [&_td:last-child>div]:flex-nowrap [&_td:last-child>div]:gap-2">
        <DataTable
          columns={columns}
          data={pacientes}
          onEdit={handleEdit}
          onDelete={handleDelete}
        />
      </div>
    </div>
  );
};
