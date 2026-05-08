import { useEffect, useState } from 'react';
import { Megaphone, Users, TrendingUp, Target } from 'lucide-react';
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { StatCard, Card } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import api from '@/utils/api';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4'];

interface MarketingData {
  active_campaigns: number;
  total_leads: number;
  leads_this_month: number;
  conversion_rate: number;
  leads_by_source: Record<string, number>;
}

export default function MarketingDashboard() {
  const [data, setData] = useState<MarketingData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<MarketingData>('/dashboard/marketing')
      .then((r) => setData(r.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;
  if (!data) return null;

  const sourcePieData = Object.entries(data.leads_by_source).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Marketing Dashboard</h1>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Active Campaigns" value={data.active_campaigns} icon={<Megaphone className="w-5 h-5" />} />
        <StatCard title="Total Leads" value={data.total_leads} icon={<Users className="w-5 h-5" />} color="bg-green-50 text-green-600" />
        <StatCard title="Leads This Month" value={data.leads_this_month} icon={<Target className="w-5 h-5" />} color="bg-yellow-50 text-yellow-600" />
        <StatCard title="Conversion Rate" value={`${data.conversion_rate}%`} icon={<TrendingUp className="w-5 h-5" />} color="bg-purple-50 text-purple-600" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <h3 className="text-base font-semibold text-gray-800 mb-4">Leads by Source</h3>
          {sourcePieData.length === 0 ? (
            <p className="text-sm text-gray-400 text-center py-8">No lead data yet</p>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={sourcePieData} cx="50%" cy="50%" outerRadius={80} dataKey="value" label={({ name }) => name}>
                  {sourcePieData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          )}
        </Card>

        <Card>
          <h3 className="text-base font-semibold text-gray-800 mb-4">Lead Sources Bar</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={sourcePieData}>
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="value" fill="#10b981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>
    </div>
  );
}
