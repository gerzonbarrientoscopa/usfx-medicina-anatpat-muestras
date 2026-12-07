import React, { useState } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { toast } from 'sonner';
import { Microscope, Loader2, ShieldCheck } from 'lucide-react';

export const LoginPage = () => {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const originalLocation = location.state?.from;
  const destination =
    originalLocation?.pathname?.startsWith('/') &&
    !originalLocation.pathname.startsWith('//')
      ? `${originalLocation.pathname}${originalLocation.search || ''}${originalLocation.hash || ''}`
      : '/';

  if (user) {
    return <Navigate to={destination} replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const result = await login(email.trim(), password);
      if (result.success) {
        toast.success('Inicio de sesión exitoso.');
        navigate(destination, { replace: true });
      } else {
        toast.error(result.error || 'No fue posible iniciar sesión.');
      }
    } catch {
      toast.error('No fue posible iniciar sesión. Intente nuevamente.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="relative flex min-h-[100dvh] items-center justify-center overflow-hidden px-4 py-10" style={{ background: "#f5f4f1" }}>
      <div className="pointer-events-none absolute inset-x-0 top-0 h-2" style={{ background: "#7d2d3b" }} />
      <div className="pointer-events-none absolute left-0 top-0 hidden h-full w-[34%] border-r lg:block" style={{ borderColor: "#e2dfd8", background: "linear-gradient(145deg, #eeece6 0%, #f5f4f1 75%)" }} />
      <div className="relative grid w-full max-w-[940px] overflow-hidden border shadow-sm lg:grid-cols-[1fr_1fr]" style={{ background: "#fffefa", borderColor: "#e2dfd8" }} data-testid="login-card">
        <section className="hidden flex-col justify-between p-10 lg:flex" style={{ background: "#243747", color: "#fffefa" }}>
          <div>
            <div className="flex h-12 w-12 items-center justify-center" style={{ background: "#7d2d3b" }}>
              <Microscope size={26} strokeWidth={1.45} />
            </div>
            <p className="mt-10 text-[10px] uppercase tracking-[0.2em]" style={{ color: "#d7c4bc" }}>USFX · Salud universitaria</p>
            <h1 className="mt-4 max-w-sm font-serif-display text-4xl font-medium leading-[1.12]">
              Anatomía patológica
            </h1>
            <p className="mt-5 max-w-sm text-sm leading-6" style={{ color: "#d0d8d9" }}>
              Plataforma clínica para la gestión de muestras, diagnósticos y resultados de Patología.
            </p>
          </div>
          <div className="border-t pt-5" style={{ borderColor: "rgba(255,255,255,.18)" }}>
            <div className="flex items-center gap-2 text-xs" style={{ color: "#d0d8d9" }}>
              <ShieldCheck size={15} />
              Acceso reservado al personal autorizado
            </div>
          </div>
        </section>
        <div className="p-6 sm:p-10 lg:p-12">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <div className="flex h-10 w-10 items-center justify-center text-white" style={{ background: "#7d2d3b" }}>
              <Microscope size={21} />
            </div>
            <div>
              <div className="font-serif-display font-semibold" style={{ color: "#243747" }}>USFX</div>
              <div className="text-[10px] uppercase tracking-[0.15em]" style={{ color: "#777c7b" }}>Anatomía patológica</div>
            </div>
          </div>
          <Card className="border-0 bg-transparent shadow-none" data-testid="login-form-card">
            <CardHeader className="space-y-3 p-0 pb-7">
              <div className="text-[10px] font-semibold uppercase tracking-[0.2em]" style={{ color: "#7d2d3b" }}>Acceso institucional</div>
              <CardTitle className="font-serif-display text-3xl font-medium leading-tight" style={{ color: "#28333b" }}>
                Ingreso al sistema
              </CardTitle>
              <CardDescription className="text-sm leading-6" style={{ color: "#777c7b" }}>
                Ingrese sus credenciales para continuar con el trabajo clínico.
              </CardDescription>
            </CardHeader>
            <CardContent className="p-0">
              <form onSubmit={handleSubmit} className="space-y-5" data-testid="login-form">
            <div className="space-y-1.5">
              <Label htmlFor="email" className="text-xs font-semibold uppercase tracking-[0.12em]" style={{ color: "#626d71" }}>Correo electrónico</Label>
              <Input
                id="email"
                data-testid="login-email-input"
                type="email"
                autoComplete="username"
                placeholder="nombre@institucion.edu"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="h-11 rounded-sm border-[#dedbd4] bg-[#f8f7f3] focus-visible:ring-[#7d2d3b]"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="password" className="text-xs font-semibold uppercase tracking-[0.12em]" style={{ color: "#626d71" }}>Contraseña</Label>
              <Input
                id="password"
                data-testid="login-password-input"
                type="password"
                autoComplete="current-password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="h-11 rounded-sm border-[#dedbd4] bg-[#f8f7f3] focus-visible:ring-[#7d2d3b]"
              />
            </div>
            <Button
              type="submit"
              data-testid="login-submit-button"
              className="h-11 w-full rounded-sm text-xs font-semibold uppercase tracking-[0.12em] text-white hover:opacity-90"
              style={{ background: "#7d2d3b" }}
              disabled={loading}
            >
              {loading ? <span className="flex items-center gap-2"><Loader2 size={16} className="animate-spin" /> Verificando acceso…</span> : 'Iniciar sesión'}
            </Button>
          </form>
          <div className="mt-7 border-t pt-5" style={{ borderColor: "#e8e5de" }}>
            <p className="text-xs leading-5" style={{ color: "#777c7b" }}>
              <span className="font-semibold" style={{ color: "#526067" }}>Acceso seguro.</span> Si necesita asistencia, contacte con el administrador del sistema de Patología.
            </p>
          </div>
            </CardContent>
          </Card>
          <div className="mt-8 text-center text-[10px] uppercase tracking-[0.16em]" style={{ color: "#8a8e8c" }}>
            Universidad Mayor, Real y Pontificia de San Francisco Xavier
          </div>
        </div>
      </div>
    </main>
  );
};
