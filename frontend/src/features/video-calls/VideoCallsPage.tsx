import { useEffect, useState } from 'react';
import { Plus, Video, ExternalLink, Clock } from 'lucide-react';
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
import { formatDateTime } from '@/utils/helpers';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface VideoCall { id: string; title: string; platform: string; meeting_link: string | null; scheduled_at: string; duration_minutes: number; status: string; host_name: string | null; }

const schema = z.object({
  title: z.string().min(1),
  platform: z.string().default('google_meet'),
  meeting_link: z.string().url('Enter a valid URL').optional().or(z.literal('')),
  scheduled_at: z.string().min(1),
  duration_minutes: z.coerce.number().min(5).max(480).default(30),
  lead_id: z.string().optional(),
  notes: z.string().optional(),
});
type FormData = z.infer<typeof schema>;

const PLATFORMS = [
  { value: 'google_meet', label: 'Google Meet' }, { value: 'zoom', label: 'Zoom' },
  { value: 'microsoft_teams', label: 'Microsoft Teams' }, { value: 'webex', label: 'Cisco Webex' }, { value: 'other', label: 'Other' },
];

const PLATFORM_COLORS: Record<string, string> = { google_meet: 'text-green-600', zoom: 'text-blue-600', microsoft_teams: 'text-purple-600', webex: 'text-teal-600', other: 'text-gray-600' };

export default function VideoCallsPage() {
  const [calls, setCalls] = useState<VideoCall[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema), defaultValues: { platform: 'google_meet', duration_minutes: 30 } });

  async function fetchCalls() {
    const res = await api.get<{ items: VideoCall[] }>('/video-calls').finally(() => setLoading(false));
    setCalls(res.data.items);
  }

  useEffect(() => { fetchCalls(); }, []);

  async function onSubmit(data: FormData) {
    try {
      await api.post('/video-calls', { ...data, scheduled_at: new Date(data.scheduled_at).toISOString() });
      toast.success('Meeting scheduled'); setShowForm(false); reset(); fetchCalls();
    } catch { toast.error('Failed to schedule'); }
  }

  async function cancelCall(id: string) {
    await api.delete(`/video-calls/${id}`); toast.success('Cancelled'); fetchCalls();
  }

  const upcoming = calls.filter(c => c.status === 'scheduled' && new Date(c.scheduled_at) > new Date());
  const past = calls.filter(c => c.status !== 'scheduled' || new Date(c.scheduled_at) <= new Date());

  function CallCard({ c }: { c: VideoCall }) {
    return (
      <Card>
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-2 mb-2">
            <Video className={`w-5 h-5 ${PLATFORM_COLORS[c.platform] ?? 'text-gray-500'}`} />
            <div>
              <p className="font-semibold text-gray-900 text-sm">{c.title}</p>
              <p className="text-xs text-gray-500 capitalize">{c.platform.replace('_', ' ')}</p>
            </div>
          </div>
          <Badge status={c.status} />
        </div>
        <div className="flex items-center gap-2 text-xs text-gray-500 mb-3">
          <Clock className="w-3.5 h-3.5" /> {formatDateTime(c.scheduled_at)} · {c.duration_minutes}min
        </div>
        <div className="flex gap-2">
          {c.meeting_link && (
            <a href={c.meeting_link} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1 text-xs text-primary-600 hover:text-primary-800 font-medium">
              <ExternalLink className="w-3.5 h-3.5" /> Join Meeting
            </a>
          )}
          {c.status === 'scheduled' && (
            <button onClick={() => cancelCall(c.id)} className="text-xs text-red-500 hover:text-red-700 ml-auto">Cancel</button>
          )}
        </div>
      </Card>
    );
  }

  return (
    <div>
      <PageHeader title="Video Calls" subtitle="Schedule and manage video meetings"
        action={<Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> Schedule Meeting</Button>}
      />

      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="space-y-6">
          {upcoming.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">Upcoming ({upcoming.length})</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {upcoming.map(c => <CallCard key={c.id} c={c} />)}
              </div>
            </div>
          )}
          {past.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">Past Meetings</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {past.slice(0, 6).map(c => <CallCard key={c.id} c={c} />)}
              </div>
            </div>
          )}
          {calls.length === 0 && <p className="text-center text-gray-400 py-16">No meetings scheduled yet</p>}
        </div>
      )}

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Schedule Meeting" size="lg">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Meeting Title *" error={errors.title?.message} {...register('title')} />
          <div className="grid grid-cols-2 gap-4">
            <Select label="Platform" options={PLATFORMS} {...register('platform')} />
            <Input label="Duration (minutes)" type="number" {...register('duration_minutes')} />
          </div>
          <Input label="Scheduled Date & Time *" type="datetime-local" error={errors.scheduled_at?.message} {...register('scheduled_at')} />
          <Input label="Meeting Link" placeholder="https://meet.google.com/..." error={errors.meeting_link?.message} {...register('meeting_link')} />
          <Input label="Lead ID (optional)" {...register('lead_id')} />
          <div>
            <label className="text-sm font-medium text-gray-700">Notes</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('notes')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Schedule Meeting</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
