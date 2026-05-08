import { useEffect, useState } from 'react';
import { Plus, Trash2, LayoutDashboard } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card, StatCard } from '@/components/ui/Card';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/utils/api';
import toast from 'react-hot-toast';
import { formatCurrency } from '@/utils/helpers';

interface Widget { id: string; widget_type: string; title: string; config: Record<string, string>; width: number; height: number; }
interface WidgetData { value: number | string; label: string; }
interface Meta { widget_types: string[]; metrics: string[]; }

const schema = z.object({
  widget_type: z.string().default('stat_card'),
  title: z.string().min(1),
  metric: z.string().default('lead_count'),
  width: z.coerce.number().default(4),
});
type FormData = z.infer<typeof schema>;

function WidgetPreview({ widget }: { widget: Widget }) {
  const [data, setData] = useState<WidgetData | null>(null);
  useEffect(() => { api.get<WidgetData>(`/dashboard-builder/data/${widget.id}`).then(r => setData(r.data)).catch(() => {}); }, [widget.id]);
  if (!data) return <Card><Spinner /></Card>;
  return <StatCard title={widget.title} value={widget.config.metric === 'revenue' || widget.config.metric === 'deal_value' ? formatCurrency(Number(data.value)) : data.value} icon={<LayoutDashboard className="w-5 h-5" />} />;
}

export default function DashboardBuilderPage() {
  const [widgets, setWidgets] = useState<Widget[]>([]);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchWidgets() {
    const [wr, mr] = await Promise.all([api.get<{ items: Widget[] }>('/dashboard-builder'), api.get<Meta>('/dashboard-builder/meta')]);
    setWidgets(wr.data.items); setMeta(mr.data); setLoading(false);
  }
  useEffect(() => { fetchWidgets(); }, []);

  async function onSubmit(data: FormData) {
    try {
      await api.post('/dashboard-builder', { widget_type: data.widget_type, title: data.title, config: { metric: data.metric }, width: data.width });
      toast.success('Widget added'); setShowForm(false); reset(); fetchWidgets();
    } catch { toast.error('Failed'); }
  }

  async function deleteWidget(id: string) {
    await api.delete(`/dashboard-builder/${id}`); toast.success('Removed'); fetchWidgets();
  }

  const typeOptions = (meta?.widget_types ?? []).map(t => ({ value: t, label: t.replace('_', ' ') }));
  const metricOptions = (meta?.metrics ?? []).map(m => ({ value: m, label: m.replace(/_/g, ' ') }));

  return (
    <div>
      <PageHeader title="Dashboard Builder" subtitle="Customize your personal dashboard"
        action={<Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> Add Widget</Button>}
      />
      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="space-y-4">
          {widgets.length === 0 && <div className="text-center py-16 text-gray-400"><LayoutDashboard className="w-12 h-12 mx-auto mb-3 opacity-30" /><p>No widgets yet. Add your first one!</p></div>}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {widgets.map(w => (
              <div key={w.id} className="relative group">
                <WidgetPreview widget={w} />
                <button onClick={() => deleteWidget(w.id)} className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 p-1 bg-red-100 text-red-600 rounded-lg transition-opacity hover:bg-red-200">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Add Dashboard Widget">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Widget Title *" error={errors.title?.message} {...register('title')} />
          <Select label="Widget Type" options={typeOptions} {...register('widget_type')} />
          <Select label="Metric" options={metricOptions} {...register('metric')} />
          <Input label="Width (1-12 columns)" type="number" min="2" max="12" {...register('width')} />
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Add Widget</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
