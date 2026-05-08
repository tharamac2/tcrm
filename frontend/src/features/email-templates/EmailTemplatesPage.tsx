import { useEffect, useState } from 'react';
import { Plus, Mail, Trash2, Edit2 } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Badge } from '@/components/ui/Badge';
import { Card } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Template { id: string; name: string; subject: string; body: string; category: string; is_html: number; created_at: string; }

const schema = z.object({
  name: z.string().min(1), subject: z.string().min(1), body: z.string().min(1),
  category: z.string().default('general'), is_html: z.coerce.number().default(0),
});
type FormData = z.infer<typeof schema>;

const CATEGORIES = [
  { value: 'general', label: 'General' }, { value: 'follow_up', label: 'Follow Up' },
  { value: 'quotation', label: 'Quotation' }, { value: 'payment', label: 'Payment' },
  { value: 'welcome', label: 'Welcome' }, { value: 'reminder', label: 'Reminder' },
];

export default function EmailTemplatesPage() {
  const [templates, setTemplates] = useState<Template[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<Template | null>(null);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchTemplates() {
    const res = await api.get<{ items: Template[] }>('/email-templates').finally(() => setLoading(false));
    setTemplates(res.data.items);
  }

  useEffect(() => { fetchTemplates(); }, []);

  function openCreate() { setEditing(null); reset({ name: '', subject: '', body: '', category: 'general', is_html: 0 }); setShowForm(true); }
  function openEdit(t: Template) { setEditing(t); reset(t); setShowForm(true); }

  async function onSubmit(data: FormData) {
    try {
      if (editing) {
        await api.put(`/email-templates/${editing.id}`, data);
        toast.success('Template updated');
      } else {
        await api.post('/email-templates', data);
        toast.success('Template created');
      }
      setShowForm(false); fetchTemplates();
    } catch { toast.error('Failed'); }
  }

  async function deleteTemplate(id: string) {
    if (!confirm('Delete this template?')) return;
    await api.delete(`/email-templates/${id}`);
    toast.success('Deleted'); fetchTemplates();
  }

  const grouped: Record<string, Template[]> = {};
  templates.forEach((t) => { if (!grouped[t.category]) grouped[t.category] = []; grouped[t.category].push(t); });

  return (
    <div>
      <PageHeader title="Email Templates" subtitle={`${templates.length} templates`}
        action={<Button onClick={openCreate}><Plus className="w-4 h-4" /> New Template</Button>}
      />

      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="space-y-6">
          {Object.entries(grouped).map(([cat, items]) => (
            <div key={cat}>
              <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3 capitalize">{cat.replace('_', ' ')}</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {items.map((t) => (
                  <Card key={t.id}>
                    <div className="flex items-start justify-between mb-2">
                      <div className="flex items-center gap-2"><Mail className="w-4 h-4 text-primary-500" /><span className="font-semibold text-sm">{t.name}</span></div>
                      <div className="flex gap-1">
                        <button onClick={() => openEdit(t)} className="p-1 text-gray-400 hover:text-primary-600"><Edit2 className="w-3.5 h-3.5" /></button>
                        <button onClick={() => deleteTemplate(t.id)} className="p-1 text-gray-400 hover:text-red-600"><Trash2 className="w-3.5 h-3.5" /></button>
                      </div>
                    </div>
                    <p className="text-xs text-gray-500 mb-2 font-medium">Subject: {t.subject}</p>
                    <p className="text-xs text-gray-400 line-clamp-3">{t.body.replace(/<[^>]+>/g, '')}</p>
                    <div className="mt-3 flex gap-2">
                      <Badge status={t.category} label={t.category.replace('_', ' ')} />
                      {t.is_html ? <Badge status="active" label="HTML" /> : null}
                    </div>
                  </Card>
                ))}
              </div>
            </div>
          ))}
          {templates.length === 0 && <p className="text-center text-gray-400 py-16">No email templates yet. Create your first one.</p>}
        </div>
      )}

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title={editing ? 'Edit Template' : 'New Email Template'} size="xl">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Input label="Template Name *" error={errors.name?.message} {...register('name')} />
            <Select label="Category" options={CATEGORIES} {...register('category')} />
          </div>
          <Input label="Subject Line *" error={errors.subject?.message} {...register('subject')} />
          <div>
            <label className="text-sm font-medium text-gray-700">Body *</label>
            <p className="text-xs text-gray-400 mb-1">Use &#123;name&#125;, &#123;company&#125;, &#123;agent&#125; as placeholders</p>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={8} {...register('body')} />
            {errors.body && <p className="text-xs text-red-600 mt-1">{errors.body.message}</p>}
          </div>
          <div className="flex items-center gap-2">
            <input type="checkbox" id="is_html" {...register('is_html')} className="w-4 h-4 rounded" />
            <label htmlFor="is_html" className="text-sm text-gray-700">HTML content</label>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>{editing ? 'Update' : 'Create'} Template</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
