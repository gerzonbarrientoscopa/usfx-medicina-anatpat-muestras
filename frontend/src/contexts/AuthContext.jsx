import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import { apiClient } from '@/lib/api';

const AuthContext = createContext(null);

const clasificarErrorAccesoInstitucional = (error) => {
  const estado = error?.response?.status;
  const detalle = String(error?.response?.data?.detail || '').toLowerCase();
  if (detalle.includes('expir')) return { tipo: 'expired' };
  if (!error?.response || estado >= 500 || estado === 503) {
    return { tipo: 'unavailable' };
  }
  return { tipo: 'unauthorized' };
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth debe ser usado dentro de AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);
  const [errorAccesoInstitucional, setErrorAccesoInstitucional] = useState(null);
  const inicializacionIniciada = useRef(false);

  const logout = useCallback(() => {
    apiClient.post('/auth/logout').catch(() => {});
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
    setErrorAccesoInstitucional(null);
    delete apiClient.defaults.headers.common['Authorization'];
  }, []);

  useEffect(() => {
    if (inicializacionIniciada.current) return;
    inicializacionIniciada.current = true;

    const inicializarSesion = async () => {
      const direccion = new URL(window.location.href);
      const parametros = direccion.searchParams;
      const nombresParametros = ['cu', 'nu', 'hu', 'iu'];
      const hayEnlaceInstitucional = nombresParametros.some((nombre) =>
        parametros.has(nombre),
      );

      if (hayEnlaceInstitucional) {
        const datosAcceso = {
          cu: parametros.get('cu') || '',
          nu: parametros.get('nu') || '',
          hu: parametros.get('hu') || '',
          iu: parametros.get('iu') || '',
        };
        nombresParametros.forEach((nombre) => parametros.delete(nombre));
        const consultaLimpia = parametros.toString();
        const rutaLimpia = `${direccion.pathname}${consultaLimpia ? `?${consultaLimpia}` : ''}${direccion.hash}`;
        window.history.replaceState(window.history.state, '', rutaLimpia);
        localStorage.removeItem('token');
        delete apiClient.defaults.headers.common['Authorization'];

        if (!datosAcceso.cu.trim() || datosAcceso.hu === '') {
          setErrorAccesoInstitucional({ tipo: 'unauthorized' });
          setLoading(false);
          return;
        }

        try {
          const respuesta = await apiClient.post('/auth/sso', datosAcceso);
          const tokenNuevo = respuesta.data?.token;
          const usuarioNuevo = respuesta.data?.usuario || respuesta.data?.user;
          if (!tokenNuevo || !usuarioNuevo) {
            throw new Error('Respuesta institucional incompleta.');
          }
          localStorage.setItem('token', tokenNuevo);
          apiClient.defaults.headers.common['Authorization'] = `Bearer ${tokenNuevo}`;
          setToken(tokenNuevo);
          setUser(usuarioNuevo);
          setErrorAccesoInstitucional(null);
        } catch (error) {
          localStorage.removeItem('token');
          setToken(null);
          setUser(null);
          delete apiClient.defaults.headers.common['Authorization'];
          setErrorAccesoInstitucional(clasificarErrorAccesoInstitucional(error));
        } finally {
          setLoading(false);
        }
        return;
      }

      const tokenGuardado = localStorage.getItem('token');
      if (!tokenGuardado) {
        setLoading(false);
        return;
      }
      setToken(tokenGuardado);
      apiClient.defaults.headers.common['Authorization'] = `Bearer ${tokenGuardado}`;
      try {
        const respuesta = await apiClient.get('/auth/me');
        setUser(respuesta.data);
      } catch {
        localStorage.removeItem('token');
        setToken(null);
        setUser(null);
        delete apiClient.defaults.headers.common['Authorization'];
      } finally {
        setLoading(false);
      }
    };

    inicializarSesion();
  }, []);

  const login = async (email, password) => {
    try {
      const response = await apiClient.post('/auth/login', { email, password });
      const { token: newToken } = response.data;
      const usuario = response.data.user || response.data.usuario;
      localStorage.setItem('token', newToken);
      setToken(newToken);
      setUser(usuario);
      setErrorAccesoInstitucional(null);
      apiClient.defaults.headers.common['Authorization'] = `Bearer ${newToken}`;
      return { success: true };
    } catch (error) {
      return { success: false, error: error.response?.data?.detail || 'Error al iniciar sesión' };
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        login,
        logout,
        loading,
        errorAccesoInstitucional,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};
