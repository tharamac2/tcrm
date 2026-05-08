import { useState, useEffect } from 'react';
import api from '@/utils/api';
import type { Notification, NotificationListResponse } from '@/types';

export function useNotifications() {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(false);

  async function fetchNotifications(): Promise<void> {
    setLoading(true);
    try {
      const response = await api.get<NotificationListResponse>('/notifications?limit=20');
      setNotifications(response.data.items);
      setUnreadCount(response.data.unread_count);
    } catch {
      // silently fail
    } finally {
      setLoading(false);
    }
  }

  async function markRead(id: string): Promise<void> {
    await api.patch(`/notifications/${id}/read`);
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, is_read: 1 } : n))
    );
    setUnreadCount((prev) => Math.max(0, prev - 1));
  }

  async function markAllRead(): Promise<void> {
    await api.post('/notifications/mark-all-read');
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: 1 })));
    setUnreadCount(0);
  }

  useEffect(() => {
    fetchNotifications();
    const interval = setInterval(fetchNotifications, 60000);
    return () => clearInterval(interval);
  }, []);

  return { notifications, unreadCount, loading, fetchNotifications, markRead, markAllRead };
}
