import { useEffect, useState } from 'react';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import { formatCurrency } from '@/utils/helpers';
import api from '@/utils/api';

interface Metric { current: number; previous: number; change_pct: number; }
interface CompData { period: string; current_label: string; previous_label: string; metrics: { leads: Metric; revenue: Metric; calls: Metric; conversions: Metric; }; }

function MetricCard({ label, data, isCurrency = false }: { label: string; data: Metric; isCurrency?: boolean }) {
  const up = data.change_pct > 0;
  const down = data.change_pct < 0;
  const fmt = (v: number) => isCurrency ? formatCurrency(v) : v.toLocaleString('en-IN');
  return (
    <Card>
      <p className="text-sm text-gray-500 mb-2">{label}</p>
      <div className="flex items-end justify-between">
        <div>
          <p className="text-2xl font-bold text-gray-900">{fmt(data.current)}</p>
          <p className="text-xs text-gray-400 mt-0.5">vs {fmt(data.previous)} prev period</p>
        </div>
        <div className={`flex items-center gap-1 text-sm font-semibold px-2 py-1 rounded-lg ${up ? 'bg-green-50 text-green-700' : down ? 'bg-red-50 text-red-700' : 'bg-gray-50 text-gray-500'}`}>
          {up ? <TrendingUp className="w-4 h-4" /> : down ? <TrendingDown className="w-4 h-4" /> : <Minus className="w-4 h-4" />}
          {Math.abs(data.change_pct)}%
        </div>
      </div>
    </Card>
  );
}

export default function ComparisonPage() {
  const [data, setData] = useState<CompData | null>(null);
  const [loading, setLoading] = useState(true);
  const [period, setPeriod] = useState('monthly');

  useEffect(() => {
    setLoading(true);
    api.get<CompData>(`/comparison?period=${period}`).then(r => setData(r.data)).finally(() => setLoading(false));
  }, [period]);

  return (
    <div>
      <PageHeader title="Period Comparison" subtitle="Current vs previous performance" />
      <div className="flex rounded-lg border border-gray-200 overflow-hidden w-fit mb-6">
        {['weekly', 'monthly', 'quarterly'].map((p) => (
          <button key={p} onClick={() => setPeriod(p)} className={`px-4 py-2 text-sm font-medium capitalize transition-colors ${period === p ? 'bg-primary-600 text-white' : 'text-gray-600 hover:bg-gray-50'}`}>{p}</button>
        ))}
      </div>

      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : data && (
        <div className="space-y-4">
          <div className="text-sm text-gray-500 bg-gray-50 rounded-lg px-4 py-2 inline-block">
            Comparing <strong>{data.current_label}</strong> vs <strong>{data.previous_label}</strong>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <MetricCard label="New Leads" data={data.metrics.leads} />
            <MetricCard label="Revenue" data={data.metrics.revenue} isCurrency />
            <MetricCard label="Calls Made" data={data.metrics.calls} />
            <MetricCard label="Conversions" data={data.metrics.conversions} />
          </div>
        </div>
      )}
    </div>
  );
}
