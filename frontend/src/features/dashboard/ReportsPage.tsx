import { useEffect, useState } from 'react';
import { FileText, FileSpreadsheet } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { Card } from '@/components/ui/Card';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Spinner } from '@/components/ui/Spinner';
import { Input } from '@/components/ui/Input';
import { formatCurrency } from '@/utils/helpers';
import api from '@/utils/api';
import toast from 'react-hot-toast';

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

async function downloadFile(url: string, filename: string) {
  const token = localStorage.getItem('access_token');
  const res = await fetch(`${BASE_URL}/api/v1${url}`, { headers: { Authorization: `Bearer ${token ?? ''}` } });
  if (!res.ok) { toast.error('Export failed'); return; }
  const blob = await res.blob();
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = filename; a.click();
}

export default function ReportsPage() {
  const [leadsReport, setLeadsReport] = useState<{ by_source: Record<string, number>; by_status: Record<string, number>; total: number } | null>(null);
  const [revenueReport, setRevenueReport] = useState<{ monthly: Array<{ month: string; revenue: number }> } | null>(null);
  const [loading, setLoading] = useState(true);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  useEffect(() => {
    Promise.all([
      api.get('/reports/leads'),
      api.get('/reports/revenue'),
    ]).then(([leads, revenue]) => {
      setLeadsReport(leads.data as typeof leadsReport);
      setRevenueReport(revenue.data as typeof revenueReport);
    }).finally(() => setLoading(false));
  }, []);

  const bySourceData = leadsReport ? Object.entries(leadsReport.by_source).map(([name, value]) => ({ name, value })) : [];
  const byStatusData = leadsReport ? Object.entries(leadsReport.by_status).map(([name, value]) => ({ name, value })) : [];

  const dateParams = startDate || endDate
    ? `?${new URLSearchParams({ ...(startDate && { start_date: startDate }), ...(endDate && { end_date: endDate }) }).toString()}`
    : '';

  return (
    <div>
      <PageHeader title="Reports" subtitle="Analytics and performance metrics" />

      <Card className="mb-6">
        <div className="flex flex-wrap items-center gap-4">
          <p className="text-sm font-medium text-gray-700">Date Range Filter:</p>
          <Input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="w-40 py-1.5 text-sm" />
          <span className="text-gray-400">to</span>
          <Input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} className="w-40 py-1.5 text-sm" />
          <div className="ml-auto flex gap-2 flex-wrap">
            <Button size="sm" variant="secondary" onClick={() => downloadFile(`/exports/leads/pdf${dateParams}`, 'leads_report.pdf')}>
              <FileText className="w-4 h-4" /> Leads PDF
            </Button>
            <Button size="sm" variant="secondary" onClick={() => downloadFile(`/exports/leads/excel${dateParams}`, 'leads_report.xlsx')}>
              <FileSpreadsheet className="w-4 h-4" /> Leads Excel
            </Button>
            <Button size="sm" variant="secondary" onClick={() => downloadFile('/exports/deals/pdf', 'deals_report.pdf')}>
              <FileText className="w-4 h-4" /> Deals PDF
            </Button>
            <Button size="sm" variant="secondary" onClick={() => downloadFile('/exports/deals/excel', 'deals_report.xlsx')}>
              <FileSpreadsheet className="w-4 h-4" /> Deals Excel
            </Button>
            <Button size="sm" variant="secondary" onClick={() => downloadFile(`/exports/calls/excel${dateParams}`, 'calls_report.xlsx')}>
              <FileSpreadsheet className="w-4 h-4" /> Calls Excel
            </Button>
          </div>
        </div>
      </Card>

      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <h3 className="text-base font-semibold text-gray-800 mb-1">Leads by Source</h3>
            <p className="text-xs text-gray-400 mb-4">Total: {leadsReport?.total ?? 0}</p>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={bySourceData}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>
          <Card>
            <h3 className="text-base font-semibold text-gray-800 mb-4">Leads by Status</h3>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={byStatusData}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>
          <Card className="lg:col-span-2">
            <h3 className="text-base font-semibold text-gray-800 mb-4">Monthly Revenue</h3>
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={revenueReport?.monthly ?? []}>
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
                <Tooltip formatter={(v) => formatCurrency(Number(v))} />
                <Bar dataKey="revenue" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>
        </div>
      )}
    </div>
  );
}
