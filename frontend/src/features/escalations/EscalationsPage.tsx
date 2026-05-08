import { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Table } from '@/components/ui/Table';
import { Badge } from '@/components/ui/Badge';
import { Pagination } from '@/components/shared/Pagination';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { FilterBar } from '@/components/shared/FilterBar';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/utils/api';
import type { Escalation, PaginatedResponse } from '@/types';
import { formatDateTime } from '@/utils/helpers';
import toast from 'react-hot-toast';

const schema = z.object({
  source_entity: z.string().min(1, 'Entity type required'),
  source_id: z.string().min(1, 'Entity ID required'),
  notes: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

const STATUS_OPTIONS = [
  { value: 'open', label: 'Open' },
  { value: 'acknowledged', label: 'Acknowledged' },
  { value: 'resolved', label: 'Resolved' },
];

export default function EscalationsPage() {
  const [escalations, setEscalations] = useState<Escalation[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [statusFilter, setStatusFilter] = useState('');
  const LIMIT = 20;

  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchEscalations() {
    setLoading(true);
    try {
      const params = new URLSearchParams({ page: String(page), limit: String(LIMIT) });
      if (statusFilter) params.set('status', statusFilter);
      const res = await api.get<PaginatedResponse<Escalation>>(`/escalations?${params}`);
      setEscalations(res.data.items);
      setTotal(res.data.total_count);
      setHasNext(res.data.has_next);
    } catch {
      toast.error('Failed to load escalations');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { fetchEscalations(); }, [page, statusFilter]);

  async function onSubmit(data: FormData) {
    try {
      await api.post('/escalations', { ...data, type: 'manual' });
      toast.success('Escalation raised');
      setShowForm(false);
      reset();
      fetchEscalations();
    } catch {
      toast.error('Failed to raise escalation');
    }
  }

  async function acknowledge(id: string) {
    try {
      await api.patch(`/escalations/${id}/acknowledge`, {});
      toast.success('Acknowledged');
      fetchEscalations();
    } catch {
      toast.error('Failed');
    }
  }

  async function resolve(id: string) {
    try {
      await api.patch(`/escalations/${id}/resolve`, {});
      toast.success('Resolved');
      fetchEscalations();
    } catch {
      toast.error('Failed');
    }
  }

  const columns = [
    { key: 'type', header: 'Type', render: (r: Escalation) => <span className="capitalize">{r.type.replace(/_/g, ' ')}</span> },
    { key: 'source_entity', header: 'Entity', render: (r: Escalation) => <span className="capitalize">{r.source_entity}</span> },
    { key: 'current_level', header: 'Level', render: (r: Escalation) => `L${r.current_level}` },
    { key: 'status', header: 'Status', render: (r: Escalation) => <Badge status={r.status} /> },
    { key: 'escalated_to_name', header: 'Assigned To', render: (r: Escalation) => r.escalated_to_name ?? '—' },
    { key: 'created_at', header: 'Raised', render: (r: Escalation) => formatDateTime(r.created_at) },
    {
      key: 'actions', header: '',
      render: (r: Escalation) => (
        <div className="flex gap-1">
          {r.status === 'open' && (
            <Button size="sm" variant="secondary" onClick={(e) => { e.stopPropagation(); acknowledge(r.id); }}>Ack</Button>
          )}
          {r.status !== 'resolved' && (
            <Button size="sm" variant="ghost" onClick={(e) => { e.stopPropagation(); resolve(r.id); }}>Resolve</Button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="Escalations"
        subtitle={`${total} total escalations`}
        action={
          <Button onClick={() => setShowForm(true)}>
            <Plus className="w-4 h-4" /> Raise Escalation
          </Button>
        }
      />

      <div className="flex flex-wrap gap-3 mb-4">
        <FilterBar
          filters={[{ key: 'status', label: 'All Statuses', value: statusFilter, options: STATUS_OPTIONS, onChange: (v) => { setStatusFilter(v); setPage(1); } }]}
        />
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={escalations} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No escalations found" />
        <Pagination page={page} totalCount={total} limit={LIMIT} hasNext={hasNext} onPageChange={setPage} />
      </div>

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Raise Escalation">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Select
            label="Entity Type *"
            options={[{ value: 'lead', label: 'Lead' }, { value: 'deal', label: 'Deal' }, { value: 'task', label: 'Task' }]}
            placeholder="Select type"
            error={errors.source_entity?.message}
            {...register('source_entity')}
          />
          <Input label="Entity ID *" placeholder="Paste UUID" error={errors.source_id?.message} {...register('source_id')} />
          <div>
            <label className="text-sm font-medium text-gray-700">Notes</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={3} {...register('notes')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Raise</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
