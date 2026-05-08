import { useEffect, useState } from 'react';
import { Users, CheckCircle, XCircle, Clock } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';

import { Spinner } from '@/components/ui/Spinner';
import api from '@/utils/api';

interface TeamMember { user_id: string; name: string; department: string | null; status: string; checked_in: boolean; checked_out: boolean; hours_worked: number | null; }
interface AvailabilityData { date: string; team: TeamMember[]; summary: Record<string, number>; }

export default function TeamAvailabilityPage() {
  const [data, setData] = useState<AvailabilityData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<AvailabilityData>('/team-availability').then(r => setData(r.data)).finally(() => setLoading(false));
    const id = setInterval(() => { api.get<AvailabilityData>('/team-availability').then(r => setData(r.data)); }, 60000);
    return () => clearInterval(id);
  }, []);

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;
  if (!data) return null;

  const getStatusColor = (s: string) => {
    if (s === 'present') return 'bg-green-100 text-green-700';
    if (s.includes('on_leave')) return 'bg-orange-100 text-orange-700';
    if (s === 'work_from_home') return 'bg-blue-100 text-blue-700';
    return 'bg-gray-100 text-gray-500';
  };

  return (
    <div>
      <PageHeader title="Team Availability" subtitle={`Today, ${data.date}`} />
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        {[
          { label: 'Present', count: data.summary['present'] ?? 0, icon: <CheckCircle className="w-5 h-5 text-green-500" /> },
          { label: 'On Leave', count: data.summary['on_leave'] ?? 0, icon: <XCircle className="w-5 h-5 text-orange-500" /> },
          { label: 'WFH', count: data.summary['work_from_home'] ?? 0, icon: <Users className="w-5 h-5 text-blue-500" /> },
          { label: 'Unknown', count: data.summary['unknown'] ?? 0, icon: <Clock className="w-5 h-5 text-gray-400" /> },
        ].map(({ label, count, icon }) => (
          <Card key={label}><div className="flex items-center justify-between"><div><p className="text-sm text-gray-500">{label}</p><p className="text-2xl font-bold mt-1">{count}</p></div>{icon}</div></Card>
        ))}
      </div>
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 divide-y divide-gray-100">
        {data.team.map((m) => (
          <div key={m.user_id} className="flex items-center justify-between px-4 py-3">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-semibold text-sm flex-shrink-0">
                {m.name.charAt(0)}
              </div>
              <div>
                <p className="font-medium text-gray-900 text-sm">{m.name}</p>
                <p className="text-xs text-gray-400">{m.department ?? '—'}</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              {m.hours_worked && <span className="text-xs text-gray-500 font-medium">{m.hours_worked}h</span>}
              <span className={`text-xs font-semibold px-2 py-1 rounded-full capitalize ${getStatusColor(m.status)}`}>
                {m.status.replace(/_/g, ' ')}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
