import { useEffect, useState } from 'react';
import { DollarSign, Users, TrendingUp, Target } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { StatCard, Card } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import { formatCurrency } from '@/utils/helpers';
import api from '@/utils/api';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4'];

interface ExecutiveData {
  total_revenue: number;
  total_leads: number;
  conversion_rate: number;
  active_users: number;
  revenue_trend: Array<{ month: string; revenue: number }>;
  leads_by_source: Array<{ source: string; count: number }>;
}

export default function FounderDashboard() {
  const [data, setData] = useState<ExecutiveData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<ExecutiveData>('/dashboard/executive')
      .then((r) => setData(r.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Executive Overview</h1>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Revenue" value={formatCurrency(data.total_revenue)} icon={<DollarSign className="w-5 h-5" />} color="bg-green-50 text-green-600" />
        <StatCard title="Total Leads" value={data.total_leads} icon={<Users className="w-5 h-5" />} />
        <StatCard title="Conversion Rate" value={`${data.conversion_rate}%`} icon={<TrendingUp className="w-5 h-5" />} color="bg-purple-50 text-purple-600" />
        <StatCard title="Active Users" value={data.active_users} icon={<Target className="w-5 h-5" />} color="bg-yellow-50 text-yellow-600" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <h3 className="text-base font-semibold text-gray-800 mb-4">Revenue Trend (6 months)</h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={data.revenue_trend}>
              <XAxis dataKey="month" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
              <Tooltip formatter={(v) => formatCurrency(Number(v))} />
              <Line type="monotone" dataKey="revenue" stroke="#3b82f6" strokeWidth={2} dot={{ r: 4 }} />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        <Card>
          <h3 className="text-base font-semibold text-gray-800 mb-4">Leads by Source</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={data.leads_by_source} cx="50%" cy="50%" outerRadius={80} dataKey="count" nameKey="source" label={({ source }) => source}>
                {data.leads_by_source.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </Card>
      </div>
    </div>
  );
}
