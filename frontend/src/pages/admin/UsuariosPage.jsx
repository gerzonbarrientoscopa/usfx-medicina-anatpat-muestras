import React, { useEffect, useState } from 'react';
import { apiClient, formatFastApiError } from '@/lib/api';
import { DataTable } from '@/components/DataTable';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useConfirmacion } from '@/contexts/ConfirmacionContext';
import { toast } from 'sonner';
import { Plus } from 'lucide-react';

export const UsuariosPage = () => {
  const confirmar = useConfirmacion();
  const [usuarios, setUsuarios] = useState([]);
  const [open, setOpen] = useState(false);
  const [editingUsuario, setEditingUsuario] = useState(null);
  const [formData, setFormData] = useState({    
    nombre: '',
    cargo: '',
    email: '',
    password: '',
    rol: 'Recepcionista',
    cu: ''
  });

  useEffect(() => {
    fetchUsuarios();
  }, []);

  const fetchUsuarios = async () => {    
    try {      
      const response = await apiClient.get('usuarios');      
      setUsuarios(response.data);
    } catch (error) {
      toast.error('Error al cargar usuarios.');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingUsuario) {        
        await apiClient.put(`/usuarios/${editingUsuario.id}`, formData);
        toast.success('Usuario actualizado.');
      } else {
        await apiClient.post('/usuarios', formData);
        toast.success('Usuario creado.');
      }
      fetchUsuarios();
      handleClose();
    } catch (error) {
      const mensajeError = formatFastApiError(error);      
      toast.error(mensajeError || 'Error al guardar usuario.');
    }
  };

  const handleDelete = async (usuario) => {
    const confirmado = await confirmar({
      titulo: 'Eliminar usuario',
      descripcion: `Se eliminará la cuenta de ${usuario.nombre || usuario.email}. Esta acción no se puede deshacer.`,
      textoConfirmar: 'Eliminar usuario',
      destructiva: true,
    });
    if (!confirmado) return;
    try {
      await apiClient.delete(`/usuarios/${usuario.id}`);
      toast.success('Usuario eliminado.');
      fetchUsuarios();
    } catch (error) {
      toast.error('Error al eliminar usuario.');
    }
  };

  const handleEdit = (usuario) => {
    setEditingUsuario(usuario);
    setFormData({ ...usuario, password: '' });
    setOpen(true);
  };

  const handleClose = () => {
    setOpen(false);
    setEditingUsuario(null);
    setFormData({ nombre: '', cargo: '', email: '', password: '', rol: 'Recepcionista', cu: '' });
  };

  const columns = [
    { header: 'Código', accessor: 'id' },
    { header: 'Correo', accessor: 'email' },
    { header: 'C.U.', accessor: 'cu' },
    { header: 'Nombre', accessor: 'nombre' },    
    { header: 'Cargo', accessor: 'cargo' },
    { header: 'Rol', accessor: 'rol' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Usuarios</h1>
          <p className="text-slate-600 mt-1">Gestionar usuarios del sistema</p>
        </div>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button className="bg-primary-600 hover:bg-primary-700" data-testid="add-usuario-button">
              <Plus className="mr-2 h-4 w-4" />
              Nuevo Usuario
            </Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-[500px]" data-testid="usuario-dialog">
            <DialogHeader>
              <DialogTitle>{editingUsuario ? 'Editar Usuario' : 'Nuevo Usuario'}</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="space-y-4">              
              <div className="space-y-2">
                <Label htmlFor="nombre">Nombre</Label>
                <Input
                  id="nombre"
                  data-testid="usuario-nombre-input"
                  value={formData.nombre}
                  onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="cargo">Cargo</Label>
                <Input
                  id="cargo"
                  data-testid="usuario-cargo-input"
                  value={formData.cargo || ''}
                  onChange={(e) => setFormData({ ...formData, cargo: e.target.value })}
                  maxLength={200}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="email">Correo</Label>
                <Input
                  id="email"
                  data-testid="usuario-email-input"
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="cu">Código universitario</Label>
                <Input
                  id="cu"
                  value={formData.cu || ''}
                  onChange={(e) => setFormData({ ...formData, cu: e.target.value })}
                  maxLength={128}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="password">Contraseña {editingUsuario && '(dejar en blanco para mantener)'}</Label>
                <Input
                  id="password"
                  data-testid="usuario-password-input"
                  type="password"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                  required={!editingUsuario}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="rol">Rol</Label>
                <Select value={formData.rol} onValueChange={(value) => setFormData({ ...formData, rol: value })}>
                  <SelectTrigger data-testid="usuario-rol-select">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="Administrador">Administrador</SelectItem>
                    <SelectItem value="Recepcionista">Recepcionista</SelectItem>
                    <SelectItem value="Medico">Médico</SelectItem>
                    <SelectItem value="Estadistica">Estadística</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="flex gap-2 justify-end">
                <Button type="button" variant="outline" onClick={handleClose}>
                  Cancelar
                </Button>
                <Button type="submit" data-testid="usuario-submit-button" className="bg-primary-600 hover:bg-primary-700">
                  {editingUsuario ? 'Actualizar' : 'Crear'}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>
      <div className="[&_th:last-child]:whitespace-nowrap [&_td:last-child]:whitespace-nowrap [&_td:last-child>div]:flex [&_td:last-child>div]:flex-row [&_td:last-child>div]:flex-nowrap [&_td:last-child>div]:gap-2">
        <DataTable
          columns={columns}
          data={usuarios}
          onEdit={handleEdit}
          onDelete={handleDelete}
        />
      </div>
    </div>
  );
};
