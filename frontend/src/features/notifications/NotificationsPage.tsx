import { useNotifications } from '@/hooks/useNotifications';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { timeAgo } from '@/utils/helpers';

export default function NotificationsPage() {
  const { notifications, unreadCount, markRead, markAllRead } = useNotifications();

  return (
    <div>
      <PageHeader title="Notifications" subtitle={`${unreadCount} unread`}
        action={unreadCount > 0 ? <Button size="sm" variant="secondary" onClick={markAllRead}>Mark all read</Button> : undefined}
      />
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 divide-y divide-gray-100">
        {notifications.length === 0 && <p className="p-8 text-center text-gray-400">No notifications</p>}
        {notifications.map((n) => (
          <div key={n.id} className={`flex items-start gap-4 px-5 py-4 cursor-pointer hover:bg-gray-50 transition-colors ${!n.is_read ? 'bg-primary-50/40' : ''}`}
            onClick={() => { if (!n.is_read) markRead(n.id); }}>
            <div className={`w-2 h-2 rounded-full mt-2 flex-shrink-0 ${!n.is_read ? 'bg-primary-500' : 'bg-gray-200'}`} />
            <div className="flex-1">
              <p className="text-sm font-medium text-gray-900">{n.title}</p>
              <p className="text-xs text-gray-500 mt-0.5">{n.body}</p>
              <p className="text-[10px] text-gray-400 mt-1">{timeAgo(n.created_at)}</p>
            </div>
            <Badge status={n.type} label={n.type.replace('_', ' ')} />
          </div>
        ))}
      </div>
    </div>
  );
}
