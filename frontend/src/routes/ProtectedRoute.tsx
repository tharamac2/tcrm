import { useEffect, useState } from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { Spinner } from '@/components/ui/Spinner';

interface ProtectedRouteProps {
  children: React.ReactNode;
  minLevel?: number;
}

export function ProtectedRoute({ children, minLevel }: ProtectedRouteProps) {
  const { isAuthenticated, user, fetchMe } = useAuth();
  const [loading, setLoading] = useState(!user && isAuthenticated);

  useEffect(() => {
    if (isAuthenticated && !user) {
      fetchMe().finally(() => setLoading(false));
    }
  }, [isAuthenticated, user]);

  if (!isAuthenticated) return <Navigate to="/login" replace />;

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Spinner size="lg" />
      </div>
    );
  }

  if (minLevel && user && user.hierarchy_level < minLevel) {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
}
