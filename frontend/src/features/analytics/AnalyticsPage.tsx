import { useEffect, useState } from 'react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import { Select } from '@/components/ui/Select';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  LineChart, Line,
} from 'recharts';
import { formatCurrency } from '@/utils/helpers';
import api from '@/utils/api';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'];

interface FunnelData { stage: string; count: number; conversion_rate: number; }
interface ForecastData { month: string; revenue: number; type: string; }
interface HeatCell { day: string; hour: number; count: number; }
interface Scorecard { user_name: string; calls_made: number; answer_rate: number; leads_converted: number; conversion_rate: number; performance_score: number; grade: string; }

export default function AnalyticsPage() {
  const [funnel, setFunnel] = useState<FunnelData[]>([]);
  const [forecast, setForecast] = useState<ForecastData[]>([]);
  const [heatmap, setHeatmap] = useState<HeatCell[]>([]);
  const [scorecard, setScorecard] = useState<Scorecard | null>(null);
  const [lostReasons, setLostReasons] = useState<Array<{ source: string; count: number }>>([]);
  const [loading, setLoading] = useState(true);
  const [scorePeriod, setScorePeriod] = useState('monthly');

  useEffect(() => {
    Promise.all([
      api.get('/analytics/funnel'),
      api.get('/analytics/forecast'),
      api.get('/analytics/heatmap'),
      api.get('/analytics/lost-reasons'),
      api.get(`/analytics/scorecard?period=${scorePeriod}`),
    ]).then(([f, fc, h, lr, sc]) => {
      setFunnel((f.data as { funnel: FunnelData[] }).funnel);
      setForecast((fc.data as { forecast: ForecastData[] }).forecast);
      setHeatmap((h.data as { cells: HeatCell[] }).cells);
      setLostReasons((lr.data as { by_source: Array<{ source: string; count: number }> }).by_source);
      setScorecard(sc.data as Scorecard);
    }).finally(() => setLoading(false));
  }, [scorePeriod]);

  const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  const maxHeat = Math.max(...heatmap.map(c => c.count), 1);

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;

  return (
    <div>
      <PageHeader title="Advanced Analytics" subtitle="Funnel, heatmap, forecasting, and performance" />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

        {/* Conversion Funnel */}
        <Card>
          <h3 className="font-semibold text-gray-800 mb-4">Lead Conversion Funnel</h3>
          <div className="space-y-3">
            {funnel.map((stage, i) => (
              <div key={stage.stage}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="capitalize font-medium">{stage.stage}</span>
                  <span className="text-gray-500">{stage.count} ({stage.conversion_rate}%)</span>
                </div>
                <div className="h-7 bg-gray-100 rounded-lg overflow-hidden">
                  <div className="h-full rounded-lg flex items-center pl-3 text-white text-xs font-medium" style={{ width: `${stage.conversion_rate}%`, backgroundColor: COLORS[i % COLORS.length] }}>
                    {stage.count > 0 ? stage.count : ''}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>

        {/* Lost Reasons */}
        <Card>
          <h3 className="font-semibold text-gray-800 mb-4">Lost Leads by Source</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={lostReasons}>
              <XAxis dataKey="source" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#ef4444" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>

        {/* Sales Forecast */}
        <Card className="lg:col-span-2">
          <h3 className="font-semibold text-gray-800 mb-4">Revenue Forecast (6 months ahead)</h3>
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={forecast}>
              <XAxis dataKey="month" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
              <Tooltip formatter={(v) => formatCurrency(Number(v))} />
              <Line type="monotone" dataKey="revenue" stroke="#3b82f6" strokeWidth={2} dot={{ r: 4 }} />
            </LineChart>
          </ResponsiveContainer>
          <div className="flex gap-4 mt-2 text-xs text-gray-500">
            <span className="flex items-center gap-1"><span className="w-6 h-0.5 bg-primary-500 inline-block" /> Actual</span>
            <span className="flex items-center gap-1"><span className="w-6 h-0.5 bg-primary-400 inline-block border-t-2 border-dashed border-primary-400" /> Forecast</span>
          </div>
        </Card>

        {/* Call Heatmap */}
        <Card>
          <h3 className="font-semibold text-gray-800 mb-4">Call Activity Heatmap (by hour)</h3>
          <div className="overflow-x-auto">
            <div className="grid gap-0.5" style={{ gridTemplateColumns: 'auto repeat(24, minmax(18px, 1fr))' }}>
              <div className="text-[10px] text-gray-400" />
              {Array.from({ length: 24 }, (_, h) => (
                <div key={h} className="text-[8px] text-gray-400 text-center">{h}</div>
              ))}
              {days.map((day) => (
                <>
                  <div key={`label-${day}`} className="text-[10px] text-gray-500 pr-1 flex items-center">{day}</div>
                  {Array.from({ length: 24 }, (_, hour) => {
                    const cell = heatmap.find(c => c.day === day && c.hour === hour);
                    const cnt = cell?.count ?? 0;
                    const opacity = cnt > 0 ? 0.15 + (cnt / maxHeat) * 0.85 : 0;
                    return (
                      <div key={`${day}-${hour}`} className="w-full aspect-square rounded-sm" style={{ backgroundColor: `rgba(37,99,235,${opacity})` }} title={`${day} ${hour}:00 — ${cnt} calls`} />
                    );
                  })}
                </>
              ))}
            </div>
          </div>
        </Card>

        {/* Performance Scorecard */}
        <Card>
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-gray-800">My Scorecard</h3>
            <Select options={[{ value: 'daily', label: 'Today' }, { value: 'weekly', label: 'This Week' }, { value: 'monthly', label: 'This Month' }]}
              value={scorePeriod} onChange={(e) => setScorePeriod(e.target.value)} className="text-sm py-1.5 w-36" />
          </div>
          {scorecard && (
            <div className="space-y-4">
              <div className="flex items-center justify-center">
                <div className={`w-24 h-24 rounded-full flex items-center justify-center text-3xl font-bold border-4 ${scorecard.performance_score >= 80 ? 'border-green-400 text-green-600' : scorecard.performance_score >= 60 ? 'border-yellow-400 text-yellow-600' : 'border-red-400 text-red-600'}`}>
                  {scorecard.grade}
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div className="bg-gray-50 rounded-lg p-3"><p className="text-gray-500 text-xs">Calls Made</p><p className="font-bold text-lg">{scorecard.calls_made}</p></div>
                <div className="bg-gray-50 rounded-lg p-3"><p className="text-gray-500 text-xs">Answer Rate</p><p className="font-bold text-lg">{scorecard.answer_rate}%</p></div>
                <div className="bg-gray-50 rounded-lg p-3"><p className="text-gray-500 text-xs">Converted</p><p className="font-bold text-lg">{scorecard.leads_converted}</p></div>
                <div className="bg-gray-50 rounded-lg p-3"><p className="text-gray-500 text-xs">Conv. Rate</p><p className="font-bold text-lg">{scorecard.conversion_rate}%</p></div>
              </div>
              <div>
                <div className="flex justify-between text-xs mb-1"><span>Performance Score</span><span className="font-bold">{scorecard.performance_score}/100</span></div>
                <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                  <div className={`h-full rounded-full ${scorecard.performance_score >= 80 ? 'bg-green-500' : scorecard.performance_score >= 60 ? 'bg-yellow-500' : 'bg-red-400'}`} style={{ width: `${scorecard.performance_score}%` }} />
                </div>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
