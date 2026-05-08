import { useEffect, useState } from 'react';
import { Plus, Play, Pause, Trash2, GitBranch } from 'lucide-react';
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
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface WorkflowRule { id: string; name: string; trigger_entity: string; trigger_event: string; conditions: unknown[]; actions: unknown[]; is_active: number; run_count: number; }
interface WfOptions { trigger_entities: string[]; trigger_events: string[]; action_types: string[]; }

const schema = z.object({ name: z.string().min(1), trigger_entity: z.string().min(1), trigger_event: z.string().min(1) });
type FormData = z.infer<typeof schema>;

export default function WorkflowsPage() {
  const [rules, setRules] = useState<WorkflowRule[]>([]);
  const [options, setOptions] = useState<WfOptions | null>(null);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchRules() {
    const [rulesRes, optRes] = await Promise.all([api.get<{ items: WorkflowRule[] }>('/workflows'), api.get<WfOptions>('/workflows/meta/options')]);
    setRules(rulesRes.data.items); setOptions(optRes.data);
    setLoading(false);
  }
  useEffect(() => { fetchRules(); }, []);

  async function onSubmit(data: FormData) {
    try { await api.post('/workflows', data); toast.success('Workflow created'); setShowForm(false); reset(); fetchRules(); }
    catch { toast.error('Failed'); }
  }

  async function toggleActive(rule: WorkflowRule) {
    await api.put(`/workflows/${rule.id}`, { is_active: rule.is_active ? 0 : 1 });
    toast.success(rule.is_active ? 'Deactivated' : 'Activated'); fetchRules();
  }

  async function deleteRule(id: string) {
    if (!confirm('Delete this workflow?')) return;
    await api.delete(`/workflows/${id}`); toast.success('Deleted'); fetchRules();
  }

  const entityOptions = (options?.trigger_entities ?? []).map(e => ({ value: e, label: e.charAt(0).toUpperCase() + e.slice(1) }));
  const eventOptions = (options?.trigger_events ?? []).map(e => ({ value: e, label: e.replace(/_/g, ' ') }));

  return (
    <div>
      <PageHeader title="Workflow Automation" subtitle="Automate repetitive tasks with trigger-based rules"
        action={<Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> New Workflow</Button>}
      />
      <div className="mb-4 p-4 bg-blue-50 border border-blue-100 rounded-xl text-sm text-blue-700">
        <strong>How it works:</strong> Define a trigger (e.g. lead created, status changed) + conditions + actions (create task, send email, notify). Workflows run automatically when the trigger fires.
      </div>

      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="space-y-3">
          {rules.length === 0 && <p className="text-center text-gray-400 py-16">No workflows yet. Create one to automate your CRM.</p>}
          {rules.map((rule) => (
            <Card key={rule.id}>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <GitBranch className={`w-5 h-5 ${rule.is_active ? 'text-green-500' : 'text-gray-400'}`} />
                  <div>
                    <p className="font-semibold text-gray-900">{rule.name}</p>
                    <p className="text-xs text-gray-500">
                      When <span className="font-medium capitalize">{rule.trigger_entity}</span> is <span className="font-medium">{rule.trigger_event.replace(/_/g, ' ')}</span>
                      {' '}· {rule.run_count} runs · {rule.conditions?.length ?? 0} conditions · {rule.actions?.length ?? 0} actions
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge status={rule.is_active ? 'active' : 'inactive'} label={rule.is_active ? 'Active' : 'Inactive'} />
                  <button onClick={() => toggleActive(rule)} className="p-1.5 text-gray-400 hover:text-primary-600 transition-colors">
                    {rule.is_active ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                  </button>
                  <button onClick={() => deleteRule(rule.id)} className="p-1.5 text-gray-400 hover:text-red-600 transition-colors">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="New Workflow Rule">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Workflow Name *" error={errors.name?.message} {...register('name')} />
          <div className="grid grid-cols-2 gap-4">
            <Select label="Trigger Entity *" options={entityOptions} placeholder="Select entity" error={errors.trigger_entity?.message} {...register('trigger_entity')} />
            <Select label="Trigger Event *" options={eventOptions} placeholder="Select event" error={errors.trigger_event?.message} {...register('trigger_event')} />
          </div>
          <p className="text-xs text-gray-500">After creating, edit the workflow to add conditions and actions.</p>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Create Workflow</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
