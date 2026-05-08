import { useEffect, useState } from 'react';
import { Plus, Target } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/utils/api';
import { useAuth } from '@/hooks/useAuth';
import toast from 'react-hot-toast';

interface Goal { id: string; metric: string; period: string; target: number; achieved: number; progress_pct: number; period_start: string; period_end: string; }

const schema = z.object({
  user_id: z.string().min(1),
  period: z.string(),
  metric: z.string(),
  target: z.coerce.number().min(1),
  period_start: z.string().min(1),
  period_end: z.string().min(1),
});
type FormData = z.infer<typeof schema>;

const METRICS = [{ value: 'calls', label: 'Calls Made' }, { value: 'leads_created', label: 'Leads Created' }, { value: 'leads_converted', label: 'Leads Converted' }, { value: 'deals_closed', label: 'Deals Closed' }, { value: 'revenue', label: 'Revenue (INR)' }];
const PERIODS = [{ value: 'daily', label: 'Daily' }, { value: 'weekly', label: 'Weekly' }, { value: 'monthly', label: 'Monthly' }];

function ProgressBar({ pct }: { pct: number }) {
  const color = pct >= 100 ? 'bg-green-500' : pct >= 60 ? 'bg-blue-500' : pct >= 30 ? 'bg-yellow-500' : 'bg-red-400';
  return (
    <div className="mt-2">
      <div className="flex justify-between text-xs text-gray-500 mb-1"><span>Progress</span><span>{pct}%</span></div>
      <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
        <div className={`h-full rounded-full transition-all ${color}`} style={{ width: `${Math.min(pct, 100)}%` }} />
      </div>
    </div>
  );
}

export default function GoalsPage() {
  const { user } = useAuth();
  const [goals, setGoals] = useState<Goal[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema), defaultValues: { period: 'monthly', metric: 'calls', user_id: user?.id ?? '' } });

  async function fetchGoals() {
    setLoading(true);
    const endpoint = (user?.hierarchy_level ?? 0) >= 2 ? '/goals' : '/goals/my';
    const res = await api.get<{ items: Goal[] }>(endpoint).finally(() => setLoading(false));
    setGoals(res.data.items);
  }

  useEffect(() => { fetchGoals(); }, []);

  async function onSubmit(data: FormData) {
    try {
      await api.post('/goals', { ...data, period_start: new Date(data.period_start).toISOString(), period_end: new Date(data.period_end).toISOString() });
      toast.success('Goal created'); setShowForm(false); reset(); fetchGoals();
    } catch { toast.error('Failed to create goal'); }
  }

  async function deleteGoal(id: string) {
    try { await api.delete(`/goals/${id}`); toast.success('Deleted'); fetchGoals(); } catch { toast.error('Failed'); }
  }

  const metricLabel = (m: string) => METRICS.find((x) => x.value === m)?.label ?? m;

  return (
    <div>
      <PageHeader title="Goals & Targets" subtitle="Track performance targets"
        action={(user?.hierarchy_level ?? 0) >= 2 ? (
          <Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> New Goal</Button>
        ) : undefined}
      />
      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {goals.length === 0 && (
            <div className="col-span-3 text-center py-16 text-gray-400">
              <Target className="w-12 h-12 mx-auto mb-3 opacity-30" />
              <p>No goals set yet</p>
            </div>
          )}
          {goals.map((g) => (
            <Card key={g.id}>
              <div className="flex items-start justify-between mb-2">
                <div>
                  <p className="font-semibold text-gray-900">{metricLabel(g.metric)}</p>
                  <p className="text-xs text-gray-500 capitalize">{g.period}</p>
                </div>
                {(user?.hierarchy_level ?? 0) >= 2 && (
                  <button onClick={() => deleteGoal(g.id)} className="text-xs text-red-400 hover:text-red-600">Remove</button>
                )}
              </div>
              <div className="flex gap-4 text-sm">
                <div><p className="text-gray-500 text-xs">Target</p><p className="font-bold text-lg text-gray-900">{g.target}</p></div>
                <div><p className="text-gray-500 text-xs">Achieved</p><p className="font-bold text-lg text-primary-600">{g.achieved}</p></div>
              </div>
              <ProgressBar pct={g.progress_pct} />
            </Card>
          ))}
        </div>
      )}

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="New Goal">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="User ID *" error={errors.user_id?.message} {...register('user_id')} defaultValue={user?.id ?? ''} />
          <div className="grid grid-cols-2 gap-4">
            <Select label="Period" options={PERIODS} {...register('period')} />
            <Select label="Metric" options={METRICS} {...register('metric')} />
            <Input label="Target *" type="number" error={errors.target?.message} {...register('target')} />
            <Input label="Period Start *" type="date" error={errors.period_start?.message} {...register('period_start')} />
            <Input label="Period End *" type="date" error={errors.period_end?.message} {...register('period_end')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Create Goal</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
