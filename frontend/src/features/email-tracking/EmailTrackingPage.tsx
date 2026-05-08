import { useEffect, useState } from 'react';
import { Mail, Eye } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';

import { StatCard } from '@/components/ui/Card';
import { Table } from '@/components/ui/Table';
import { Spinner } from '@/components/ui/Spinner';
import { formatDateTime } from '@/utils/helpers';
import api from '@/utils/api';

interface TrackedEmail { id: string; to_email: string; subject: string; open_count: number; first_opened_at: string | null; sent_at: string; }
interface Stats { total_sent: number; total_opens: number; unique_opens: number; open_rate: number; }

export default function EmailTrackingPage() {
  const [emails, setEmails] = useState<TrackedEmail[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get<{ items: TrackedEmail[] }>('/email-tracking'),
      api.get<Stats>('/email-tracking/stats'),
    ]).then(([e, s]) => { setEmails(e.data.items); setStats(s.data); }).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;

  const columns = [
    { key: 'to_email', header: 'To', render: (r: TrackedEmail) => <span className="font-medium">{r.to_email}</span> },
    { key: 'subject', header: 'Subject', render: (r: TrackedEmail) => <span className="text-sm">{r.subject}</span> },
    { key: 'sent_at', header: 'Sent', render: (r: TrackedEmail) => formatDateTime(r.sent_at) },
    { key: 'open_count', header: 'Opens', render: (r: TrackedEmail) => (
      <span className={`flex items-center gap-1 font-semibold ${r.open_count > 0 ? 'text-green-600' : 'text-gray-400'}`}>
        <Eye className="w-3.5 h-3.5" /> {r.open_count}
      </span>
    )},
    { key: 'first_opened_at', header: 'First Opened', render: (r: TrackedEmail) => r.first_opened_at ? formatDateTime(r.first_opened_at) : <span className="text-gray-400">Not yet</span> },
  ];

  return (
    <div>
      <PageHeader title="Email Tracking" subtitle="Track when leads open your emails" />
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <StatCard title="Emails Sent" value={stats.total_sent} icon={<Mail className="w-5 h-5" />} />
          <StatCard title="Total Opens" value={stats.total_opens} icon={<Eye className="w-5 h-5" />} color="bg-green-50 text-green-600" />
          <StatCard title="Unique Opens" value={stats.unique_opens} icon={<Eye className="w-5 h-5" />} color="bg-blue-50 text-blue-600" />
          <StatCard title="Open Rate" value={`${stats.open_rate}%`} icon={<Mail className="w-5 h-5" />} color="bg-purple-50 text-purple-600" />
        </div>
      )}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={emails} loading={false} keyExtractor={(r) => r.id} emptyMessage="No tracked emails yet" />
      </div>
    </div>
  );
}
