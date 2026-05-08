import { useEffect, useState } from 'react';
import { timeAgo } from '@/utils/helpers';
import api from '@/utils/api';

interface Activity { id: string; action: string; entity_type: string; user_name: string; created_at: string; }

export function ActivityFeed({ limit = 10 }: { limit?: number }) {
  const [activities, setActivities] = useState<Activity[]>([]);

  useEffect(() => {
    api.get<{ items: Activity[] }>(`/audit?limit=${limit}`).then((r) => setActivities(r.data.items)).catch(() => {});
    const id = setInterval(() => {
      api.get<{ items: Activity[] }>(`/audit?limit=${limit}`).then((r) => setActivities(r.data.items)).catch(() => {});
    }, 30000);
    return () => clearInterval(id);
  }, [limit]);

  if (activities.length === 0) return <p className="text-sm text-gray-400">No recent activity</p>;

  return (
    <div className="space-y-2">
      {activities.map((a) => (
        <div key={a.id} className="flex items-start gap-3 py-2 border-b border-gray-50 last:border-0">
          <div className="w-7 h-7 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-bold text-xs flex-shrink-0">
            {a.user_name?.charAt(0) ?? 'S'}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-xs text-gray-700">
              <span className="font-medium">{a.user_name}</span>
              {' '}<span className="capitalize text-gray-500">{a.action.replace('.', ' ').replace(/_/g, ' ')}</span>
              {' '}<span className="text-gray-400">{a.entity_type}</span>
            </p>
            <p className="text-[10px] text-gray-400">{timeAgo(a.created_at)}</p>
          </div>
        </div>
      ))}
    </div>
  );
}
