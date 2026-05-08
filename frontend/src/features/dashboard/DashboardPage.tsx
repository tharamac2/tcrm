import { useAuth } from '@/hooks/useAuth';
import TelecallerDashboard from './TelecallerDashboard';
import MarketingDashboard from './MarketingDashboard';
import AccountsDashboard from './AccountsDashboard';
import HRDashboard from './HRDashboard';
import AdminDashboard from './AdminDashboard';
import FounderDashboard from './FounderDashboard';

export default function DashboardPage() {
  const { user } = useAuth();
  const roleName = user?.role?.name ?? '';

  if (roleName === 'Founder') return <FounderDashboard />;
  if (roleName === 'Admin') return <AdminDashboard />;
  if (roleName === 'HR') return <HRDashboard />;
  if (roleName === 'Accounts') return <AccountsDashboard />;
  if (roleName === 'Telecaller') return <TelecallerDashboard />;
  if (roleName === 'Marketing') return <MarketingDashboard />;

  return (
    <div className="flex items-center justify-center h-64 text-gray-500">
      Loading dashboard…
    </div>
  );
}
