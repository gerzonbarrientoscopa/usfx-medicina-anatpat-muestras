import React, { useEffect, useState } from 'react';
import { apiClient } from '@/lib/api';
import { DashboardCard } from '@/components/DashboardCard';
import { Users, Building2, UserPlus, FlaskConical } from 'lucide-react';

export const DashboardPage = () => {
  const [stats, setStats] = useState({
    usuarios: 0,
    centros: 0,
    pacientes: 0,
    tiposMuestras: 0
  });

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const [usuarios, centros, pacientes, tipos] = await Promise.all([
        apiClient.get('/usuarios'),
        apiClient.get('/centros-salud'),
        apiClient.get('/pacientes'),
        apiClient.get('/tipos-muestras')
      ]);
      
      setStats({
        usuarios: usuarios.data.paginacion?.total ?? usuarios.data.length,
        centros: centros.data.paginacion?.total ?? centros.data.length,
        pacientes: pacientes.data.paginacion?.total ?? pacientes.data.length,
        tiposMuestras: tipos.data.paginacion?.total ?? tipos.data.length
      });
    } catch (error) {
      console.error('Error loading stats:', error);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Dashboard</h1>
        <p className="text-slate-600 mt-1">Panel de administración</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <DashboardCard
          title="Usuarios"
          value={stats.usuarios}
          icon={Users}
          description="Total de usuarios registrados"
        />
        <DashboardCard
          title="Centros de Salud"
          value={stats.centros}
          icon={Building2}
          description="Centros registrados"
        />
        <DashboardCard
          title="Pacientes"
          value={stats.pacientes}
          icon={UserPlus}
          description="Pacientes en sistema"
        />
        <DashboardCard
          title="Tipos de Muestras"
          value={stats.tiposMuestras}
          icon={FlaskConical}
          description="Tipos configurados"
        />
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6">
        <h2 className="text-xl font-semibold text-slate-900 mb-4">Bienvenido al Sistema de Patología</h2>
        <p className="text-slate-600 mb-4">
          Este sistema le permite gestionar de manera eficiente todos los aspectos del laboratorio de patología:
        </p>
        <ul className="space-y-2 text-slate-600">
          <li className="flex items-start">
            <span className="text-primary-600 mr-2">•</span>
            <span>Administración completa de usuarios, pacientes y centros de salud</span>
          </li>
          <li className="flex items-start">
            <span className="text-primary-600 mr-2">•</span>
            <span>Gestión jerárquica de tipos de muestras, muestras y tarifas</span>
          </li>
          <li className="flex items-start">
            <span className="text-primary-600 mr-2">•</span>
            <span>Catálogos configurables: Flora Microbiana, Diagnósticos y Sistema Bethesda</span>
          </li>
        </ul>
      </div>
    </div>
  );
};
