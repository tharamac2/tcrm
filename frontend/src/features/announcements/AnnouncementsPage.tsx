import { useEffect, useState } from 'react';
import { Plus, Bell, CheckCircle2 } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Badge } from '@/components/ui/Badge';
import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useAuth } from '@/hooks/useAuth';
import { timeAgo } from '@/utils/helpers';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Announcement { id: string; title: string; body: string; priority: string; created_at: string; is_read: boolean; read_count: number; }

const schema = z.object({
  title: z.string().min(1, 'Title required'),
  body: z.string().min(1, 'Body required'),
  priority: z.string().default('normal'),
});
type FormData = z.infer<typeof schema>;

const PRIORITY_OPTIONS = [{ value: 'normal', label: 'Normal' }, { value: 'high', label: 'High' }, { value: 'urgent', label: 'Urgent' }];

export default function AnnouncementsPage() {
  const { user } = useAuth();
  const [announcements, setAnnouncements] = useState<Announcement[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const canCreate = (user?.hierarchy_level ?? 0) >= 2;
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchAnnouncements() {
    const res = await api.get<{ items: Announcement[] }>('/announcements').finally(() => setLoading(false));
    setAnnouncements(res.data.items);
  }

  useEffect(() => { fetchAnnouncements(); }, []);

  async function markRead(id: string) {
    await api.post(`/announcements/${id}/read`);
    setAnnouncements(prev => prev.map(a => a.id === id ? { ...a, is_read: true } : a));
  }

  async function onSubmit(data: FormData) {
    try { await api.post('/announcements', data); toast.success('Announcement posted'); setShowForm(false); reset(); fetchAnnouncements(); }
    catch { toast.error('Failed'); }
  }

  const unread = announcements.filter(a => !a.is_read).length;

  return (
    <div>
      <PageHeader title="Announcements" subtitle={`${unread} unread`}
        action={canCreate ? <Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> Post Announcement</Button> : undefined}
      />

      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="space-y-4">
          {announcements.length === 0 && <p className="text-center text-gray-400 py-16">No announcements</p>}
          {announcements.map((a) => (
            <Card key={a.id} className={!a.is_read ? 'border-primary-200 bg-primary-50/30' : ''}>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3 mb-2">
                  <Bell className={`w-5 h-5 flex-shrink-0 ${a.priority === 'urgent' ? 'text-red-500' : a.priority === 'high' ? 'text-orange-500' : 'text-primary-500'}`} />
                  <div>
                    <h3 className="font-semibold text-gray-900">{a.title}</h3>
                    <p className="text-xs text-gray-400">{timeAgo(a.created_at)} · {a.read_count} reads</p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge status={a.priority} />
                  {!a.is_read && (
                    <button onClick={() => markRead(a.id)} className="flex items-center gap-1 text-xs text-primary-600 hover:text-primary-800 font-medium">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Mark read
                    </button>
                  )}
                  {a.is_read && <span className="text-xs text-green-600 font-medium">Read</span>}
                </div>
              </div>
              <p className="text-sm text-gray-700 mt-2 ml-8">{a.body}</p>
            </Card>
          ))}
        </div>
      )}

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Post Announcement">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Title *" error={errors.title?.message} {...register('title')} />
          <Select label="Priority" options={PRIORITY_OPTIONS} {...register('priority')} />
          <div>
            <label className="text-sm font-medium text-gray-700">Message *</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={5} {...register('body')} />
            {errors.body && <p className="text-xs text-red-600 mt-1">{errors.body.message}</p>}
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Post</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
