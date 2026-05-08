import { useEffect, useState } from 'react';
import { Trophy, Medal } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';

import { Spinner } from '@/components/ui/Spinner';
import api from '@/utils/api';

interface Rank { rank: number; user_id: string; name: string; score: number; }
interface LeaderboardData { period: string; metric: string; rankings: Rank[]; }

const PERIODS = [{ value: 'daily', label: 'Today' }, { value: 'weekly', label: 'This Week' }, { value: 'monthly', label: 'This Month' }, { value: 'all_time', label: 'All Time' }];
const METRICS = [{ value: 'calls', label: 'Calls Made' }, { value: 'leads_converted', label: 'Leads Converted' }, { value: 'revenue', label: 'Revenue' }];

function RankIcon({ rank }: { rank: number }) {
  if (rank === 1) return <Trophy className="w-5 h-5 text-yellow-500" />;
  if (rank === 2) return <Medal className="w-5 h-5 text-gray-400" />;
  if (rank === 3) return <Medal className="w-5 h-5 text-amber-600" />;
  return <span className="w-5 h-5 flex items-center justify-center text-sm font-bold text-gray-400">#{rank}</span>;
}

export default function LeaderboardPage() {
  const [data, setData] = useState<LeaderboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [period, setPeriod] = useState('monthly');
  const [metric, setMetric] = useState('calls');

  useEffect(() => {
    setLoading(true);
    api.get<LeaderboardData>(`/leaderboard?period=${period}&metric=${metric}`)
      .then((r) => setData(r.data))
      .finally(() => setLoading(false));
  }, [period, metric]);

  const metricLabel = METRICS.find((m) => m.value === metric)?.label ?? metric;

  return (
    <div>
      <PageHeader title="Leaderboard" subtitle="Top performers across the team" />
      <div className="flex gap-3 mb-6">
        <div className="flex rounded-lg border border-gray-200 overflow-hidden">
          {PERIODS.map((p) => (
            <button key={p.value} onClick={() => setPeriod(p.value)}
              className={`px-4 py-2 text-sm font-medium transition-colors ${period === p.value ? 'bg-primary-600 text-white' : 'text-gray-600 hover:bg-gray-50'}`}>
              {p.label}
            </button>
          ))}
        </div>
        <div className="flex rounded-lg border border-gray-200 overflow-hidden">
          {METRICS.map((m) => (
            <button key={m.value} onClick={() => setMetric(m.value)}
              className={`px-4 py-2 text-sm font-medium transition-colors ${metric === m.value ? 'bg-primary-600 text-white' : 'text-gray-600 hover:bg-gray-50'}`}>
              {m.label}
            </button>
          ))}
        </div>
      </div>

      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="space-y-3">
          {data?.rankings.length === 0 && <p className="text-center text-gray-400 py-16">No data for this period</p>}
          {data?.rankings.map((r, idx) => (
            <div key={r.user_id} className={`flex items-center gap-4 p-4 rounded-xl border transition-all ${idx === 0 ? 'border-yellow-200 bg-yellow-50' : idx === 1 ? 'border-gray-200 bg-gray-50' : idx === 2 ? 'border-amber-100 bg-amber-50' : 'border-gray-100 bg-white'} shadow-sm`}>
              <RankIcon rank={r.rank} />
              <div className="w-10 h-10 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-bold text-sm flex-shrink-0">
                {r.name.charAt(0)}
              </div>
              <div className="flex-1">
                <p className="font-semibold text-gray-900">{r.name}</p>
                <p className="text-xs text-gray-500">{metricLabel}</p>
              </div>
              <div className="text-right">
                <p className="text-2xl font-bold text-primary-600">
                  {metric === 'revenue' ? `₹${r.score.toLocaleString('en-IN')}` : r.score}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
