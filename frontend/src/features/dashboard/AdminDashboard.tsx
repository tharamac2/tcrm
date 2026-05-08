import { useEffect, useState } from 'react';
import { AlertTriangle, CheckSquare, Users, UserSquare } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { StatCard, Card } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import { ActivityFeed } from '@/components/shared/ActivityFeed';
import api from '@/utils/api';

interface OperationsData {
  open_escalations: number;
  overdue_tasks: number;
  active_users: number;
  leads_today: number;
}

interface LeadStats {
  new: number; contacted: number; interested: number;
  not_interested: number; converted: number; lost: number; total: number;
}

export default function AdminDashboard() {
  const [ops, setOps] = useState<OperationsData | null>(null);
  const [leadStats, setLeadStats] = useState<LeadStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get<OperationsData>('/dashboard/operations'),
      api.get<LeadStats>('/leads/stats'),
    ]).then(([opsR, statsR]) => {
      setOps(opsR.data);
      setLeadStats(statsR.data);
    }).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;
  if (!ops) return null;

  const leadChartData = leadStats
    ? Object.entries(leadStats)
        .filter(([k]) => k !== 'total')
        .map(([name, value]) => ({ name: name.replace('_', ' '), value }))
    : [];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Admin Dashboard</h1>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Open Escalations" value={ops.open_escalations} icon={<AlertTriangle className="w-5 h-5" />} color="bg-red-50 text-red-600" />
        <StatCard title="Overdue Tasks" value={ops.overdue_tasks} icon={<CheckSquare className="w-5 h-5" />} color="bg-orange-50 text-orange-600" />
        <StatCard title="Active Users" value={ops.active_users} icon={<Users className="w-5 h-5" />} color="bg-green-50 text-green-600" />
        <StatCard title="Leads Today" value={ops.leads_today} icon={<UserSquare className="w-5 h-5" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <h3 className="text-base font-semibold text-gray-800 mb-4">Lead Status Distribution</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={leadChartData}>
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
        <Card>
          <h3 className="text-base font-semibold text-gray-800 mb-4">Recent Activity</h3>
          <ActivityFeed limit={8} />
        </Card>
      </div>
    </div>
  );
}
