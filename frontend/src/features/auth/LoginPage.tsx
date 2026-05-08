import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import toast from 'react-hot-toast';
import { AxiosError } from 'axios';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email'),
  password: z.string().min(1, 'Password is required'),
});

type LoginForm = z.infer<typeof loginSchema>;

export default function LoginPage() {
  const navigate = useNavigate();
  const { login, isAuthenticated } = useAuth();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({ resolver: zodResolver(loginSchema) });

  if (isAuthenticated) {
    navigate('/dashboard', { replace: true });
    return null;
  }

  async function onSubmit(data: LoginForm) {
    try {
      await login(data.email, data.password);
      toast.success('Welcome back!');
      navigate('/dashboard');
    } catch (err) {
      const axiosErr = err as AxiosError<{ detail: { message: string } }>;
      const msg = axiosErr.response?.data?.detail?.message ?? 'Login failed';
      toast.error(msg);
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-50 to-primary-100 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-md p-8">
        <div className="text-center mb-8">
          <div className="w-14 h-14 bg-primary-600 rounded-2xl flex items-center justify-center text-white font-bold text-2xl mx-auto mb-4">
            TC
          </div>
          <h1 className="text-2xl font-bold text-gray-900">Tharamac CRM</h1>
          <p className="mt-1 text-sm text-gray-500">Sign in to your account</p>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input
            label="Email"
            type="email"
            placeholder="you@tharamac.com"
            error={errors.email?.message}
            {...register('email')}
          />
          <Input
            label="Password"
            type="password"
            placeholder="••••••••"
            error={errors.password?.message}
            {...register('password')}
          />
          <Button type="submit" loading={isSubmitting} className="w-full mt-2" size="lg">
            Sign In
          </Button>
        </form>

        <div className="mt-6 p-4 bg-gray-50 rounded-lg">
          <p className="text-xs font-semibold text-gray-500 mb-2">Demo Credentials</p>
          <div className="grid grid-cols-2 gap-1 text-xs text-gray-600">
            <span>founder@tharamac.com</span><span className="text-gray-400">Founder@1234</span>
            <span>admin@tharamac.com</span><span className="text-gray-400">Admin@1234</span>
            <span>telecaller@tharamac.com</span><span className="text-gray-400">Tele@1234</span>
            <span>accounts@tharamac.com</span><span className="text-gray-400">Accounts@1234</span>
          </div>
        </div>
      </div>
    </div>
  );
}
