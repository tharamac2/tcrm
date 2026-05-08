import { useEffect, useState } from 'react';
import { Phone, Users, Calendar, TrendingUp } from 'lucide-react';
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { StatCard } from '@/components/ui/Card';
import { Card } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import { OnboardingWidget } from '@/components/shared/OnboardingWidget';
import api from '@/utils/api';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4'];

interface DashboardData {
  leads_assigned: number;
  follow_ups_today: number;
  calls_today: number;
  calls_this_week: number;
  call_outcomes: Record<string, number>;
  daily_calls: Array<{ date: string; count: number }>;
}

export default function TelecallerDashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<DashboardData>('/dashboard/telecaller')
      .then((r) => setData(r.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;
  if (!data) return null;

  const outcomePieData = Object.entries(data.call_outcomes).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">My Dashboard</h1>
      <OnboardingWidget />
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Leads Assigned" value={data.leads_assigned} icon={<Users className="w-5 h-5" />} />
        <StatCard title="Follow-ups Today" value={data.follow_ups_today} icon={<Calendar className="w-5 h-5" />} color="bg-yellow-50 text-yellow-600" />
        <StatCard title="Calls Today" value={data.calls_today} icon={<Phone className="w-5 h-5" />} color="bg-green-50 text-green-600" />
        <StatCard title="Calls This Week" value={data.calls_this_week} icon={<TrendingUp className="w-5 h-5" />} color="bg-purple-50 text-purple-600" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <h3 className="text-base font-semibold text-gray-800 mb-4">Call Outcomes</h3>
          {outcomePieData.length === 0 ? (
            <p className="text-sm text-gray-400 text-center py-8">No call data yet</p>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={outcomePieData} cx="50%" cy="50%" outerRadius={80} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                  {outcomePieData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          )}
        </Card>

        <Card>
          <h3 className="text-base font-semibold text-gray-800 mb-4">Daily Calls (Last 7 Days)</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data.daily_calls}>
              <XAxis dataKey="date" tickFormatter={(v) => v.slice(5)} tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>
    </div>
  );
}
