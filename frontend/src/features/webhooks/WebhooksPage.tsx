import { useEffect, useState } from 'react';
import { Plus, Trash2, Send, Globe } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';

import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { timeAgo } from '@/utils/helpers';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Webhook { id: string; name: string; url: string; events: string[]; is_active: number; success_count: number; failure_count: number; last_triggered_at: string | null; }

const schema = z.object({ name: z.string().min(1), url: z.string().url('Enter a valid URL'), secret: z.string().optional() });
type FormData = z.infer<typeof schema>;

const ALL_EVENTS = [
  'lead.created', 'lead.status_changed', 'lead.assigned', 'deal.created',
  'deal.stage_changed', 'deal.payment_updated', 'task.created', 'task.completed',
  'escalation.created', 'escalation.resolved', 'call_log.created',
];

export default function WebhooksPage() {
  const [webhooks, setWebhooks] = useState<Webhook[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [selectedEvents, setSelectedEvents] = useState<Set<string>>(new Set());
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchWebhooks() {
    const res = await api.get<{ items: Webhook[] }>('/webhooks').finally(() => setLoading(false));
    setWebhooks(res.data.items);
  }
  useEffect(() => { fetchWebhooks(); }, []);

  async function onSubmit(data: FormData) {
    if (selectedEvents.size === 0) { toast.error('Select at least one event'); return; }
    try { await api.post('/webhooks', { ...data, events: [...selectedEvents] }); toast.success('Webhook created'); setShowForm(false); reset(); setSelectedEvents(new Set()); fetchWebhooks(); }
    catch { toast.error('Failed'); }
  }

  async function testWebhook(id: string) {
    const res = await api.post<{ success: boolean; status_code?: number }>(`/webhooks/${id}/test`);
    if (res.data.success) toast.success(`Test sent! Status: ${res.data.status_code}`);
    else toast.error('Test failed');
  }

  async function deleteWebhook(id: string) {
    await api.delete(`/webhooks/${id}`); toast.success('Deleted'); fetchWebhooks();
  }

  return (
    <div>
      <PageHeader title="Webhooks" subtitle="Push CRM events to external systems"
        action={<Button onClick={() => { setShowForm(true); setSelectedEvents(new Set()); }}><Plus className="w-4 h-4" /> Add Webhook</Button>}
      />
      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="space-y-4">
          {webhooks.length === 0 && <p className="text-center text-gray-400 py-16">No webhooks configured</p>}
          {webhooks.map((hook) => (
            <Card key={hook.id}>
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-3">
                  <Globe className="w-5 h-5 text-primary-500 mt-0.5 flex-shrink-0" />
                  <div>
                    <p className="font-semibold text-gray-900">{hook.name}</p>
                    <p className="text-xs text-gray-400 font-mono mt-0.5">{hook.url}</p>
                    <div className="flex flex-wrap gap-1 mt-2">
                      {hook.events?.map((e) => <span key={e} className="text-[10px] bg-primary-50 text-primary-700 px-1.5 py-0.5 rounded font-mono">{e}</span>)}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2 ml-4">
                  <div className="text-right text-xs text-gray-500">
                    <p className="text-green-600">{hook.success_count} ok</p>
                    <p className="text-red-500">{hook.failure_count} failed</p>
                    {hook.last_triggered_at && <p className="text-gray-400">{timeAgo(hook.last_triggered_at)}</p>}
                  </div>
                  <Button size="sm" variant="secondary" onClick={() => testWebhook(hook.id)}><Send className="w-3.5 h-3.5" /> Test</Button>
                  <button onClick={() => deleteWebhook(hook.id)} className="p-1.5 text-gray-400 hover:text-red-600"><Trash2 className="w-4 h-4" /></button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="New Webhook" size="lg">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Webhook Name *" error={errors.name?.message} {...register('name')} />
          <Input label="Endpoint URL *" placeholder="https://your-app.com/webhook" error={errors.url?.message} {...register('url')} />
          <Input label="Secret (for signature verification)" placeholder="optional secret key" {...register('secret')} />
          <div>
            <p className="text-sm font-medium text-gray-700 mb-2">Events to listen for *</p>
            <div className="grid grid-cols-2 gap-2">
              {ALL_EVENTS.map((e) => (
                <label key={e} className="flex items-center gap-2 text-xs cursor-pointer">
                  <input type="checkbox" checked={selectedEvents.has(e)} onChange={() => setSelectedEvents(prev => { const n = new Set(prev); n.has(e) ? n.delete(e) : n.add(e); return n; })} className="w-3.5 h-3.5 rounded" />
                  <span className="font-mono text-gray-600">{e}</span>
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Create Webhook</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
