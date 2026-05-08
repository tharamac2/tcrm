import { useEffect, useState } from 'react';
import { DollarSign, TrendingDown, AlertCircle, Briefcase } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { StatCard, Card } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import { formatCurrency, formatDate } from '@/utils/helpers';
import { Badge } from '@/components/ui/Badge';
import api from '@/utils/api';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444'];

interface AccountsData {
  total_pipeline: number;
  revenue_received: number;
  outstanding: number;
  overdue_count: number;
  by_stage: Array<{ stage: string; count: number; value: number }>;
  by_payment_status: Record<string, number>;
  overdue_deals: Array<{ id: string; title: string; value: number; due: string }>;
}

export default function AccountsDashboard() {
  const [data, setData] = useState<AccountsData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<AccountsData>('/dashboard/accounts')
      .then((r) => setData(r.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;
  if (!data) return null;

  const paymentPieData = Object.entries(data.by_payment_status).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Accounts Dashboard</h1>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Pipeline" value={formatCurrency(data.total_pipeline)} icon={<Briefcase className="w-5 h-5" />} />
        <StatCard title="Revenue Received" value={formatCurrency(data.revenue_received)} icon={<DollarSign className="w-5 h-5" />} color="bg-green-50 text-green-600" />
        <StatCard title="Outstanding" value={formatCurrency(data.outstanding)} icon={<TrendingDown className="w-5 h-5" />} color="bg-yellow-50 text-yellow-600" />
        <StatCard title="Overdue Deals" value={data.overdue_count} icon={<AlertCircle className="w-5 h-5" />} color="bg-red-50 text-red-600" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <h3 className="text-base font-semibold text-gray-800 mb-4">Revenue by Stage</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data.by_stage}>
              <XAxis dataKey="stage" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v) => formatCurrency(Number(v))} />
              <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>

        <Card>
          <h3 className="text-base font-semibold text-gray-800 mb-4">Payment Status</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={paymentPieData} cx="50%" cy="50%" outerRadius={80} dataKey="value" label={({ name }) => name}>
                {paymentPieData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </Card>
      </div>

      <Card>
        <h3 className="text-base font-semibold text-gray-800 mb-4">Overdue Payments</h3>
        {data.overdue_deals.length === 0 ? (
          <p className="text-sm text-gray-400 py-4 text-center">No overdue deals</p>
        ) : (
          <table className="min-w-full text-sm">
            <thead><tr className="text-left text-xs text-gray-500 uppercase"><th className="pb-2">Title</th><th className="pb-2">Value</th><th className="pb-2">Due Date</th></tr></thead>
            <tbody className="divide-y divide-gray-100">
              {data.overdue_deals.map((d) => (
                <tr key={d.id}>
                  <td className="py-2 font-medium text-gray-800">{d.title}</td>
                  <td className="py-2">{formatCurrency(d.value)}</td>
                  <td className="py-2"><Badge status="overdue" label={formatDate(d.due)} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}
