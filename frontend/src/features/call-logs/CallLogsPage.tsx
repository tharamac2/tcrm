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
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/utils/api';
import type { CallLog, PaginatedResponse } from '@/types';
import { formatDateTime } from '@/utils/helpers';
import toast from 'react-hot-toast';

const schema = z.object({
  lead_id: z.string().min(1, 'Lead ID is required'),
  called_at: z.string().min(1, 'Date/time required'),
  duration_minutes: z.coerce.number().min(0),
  direction: z.string().default('outbound'),
  outcome: z.string().min(1, 'Outcome required'),
  notes: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

const OUTCOME_OPTIONS = [
  { value: 'answered', label: 'Answered' },
  { value: 'not_answered', label: 'Not Answered' },
  { value: 'busy', label: 'Busy' },
  { value: 'callback_requested', label: 'Callback Requested' },
  { value: 'interested', label: 'Interested' },
  { value: 'not_interested', label: 'Not Interested' },
  { value: 'converted', label: 'Converted' },
];

export default function CallLogsPage() {
  const [logs, setLogs] = useState<CallLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const LIMIT = 20;

  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { direction: 'outbound', duration_minutes: 0 },
  });

  async function fetchLogs() {
    setLoading(true);
    try {
      const res = await api.get<PaginatedResponse<CallLog>>(`/call-logs?page=${page}&limit=${LIMIT}`);
      setLogs(res.data.items);
      setTotal(res.data.total_count);
      setHasNext(res.data.has_next);
    } catch {
      toast.error('Failed to load call logs');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { fetchLogs(); }, [page]);

  async function onSubmit(data: FormData) {
    try {
      await api.post('/call-logs', { ...data, called_at: new Date(data.called_at).toISOString() });
      toast.success('Call logged');
      setShowForm(false);
      reset();
      fetchLogs();
    } catch {
      toast.error('Failed to log call');
    }
  }

  const columns = [
    { key: 'lead_contact_name', header: 'Lead', render: (r: CallLog) => r.lead_contact_name ?? r.lead_id },
    { key: 'telecaller_name', header: 'Telecaller', render: (r: CallLog) => r.telecaller_name ?? '—' },
    { key: 'called_at', header: 'Called At', render: (r: CallLog) => formatDateTime(r.called_at) },
    { key: 'direction', header: 'Direction', render: (r: CallLog) => <span className="capitalize">{r.direction}</span> },
    { key: 'duration_minutes', header: 'Duration', render: (r: CallLog) => `${r.duration_minutes}m` },
    { key: 'outcome', header: 'Outcome', render: (r: CallLog) => <Badge status={r.outcome} label={r.outcome.replace(/_/g, ' ')} /> },
  ];

  return (
    <div>
      <PageHeader
        title="Call Logs"
        subtitle={`${total} total calls`}
        action={
          <Button onClick={() => setShowForm(true)}>
            <Plus className="w-4 h-4" /> Log Call
          </Button>
        }
      />

      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={logs} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No call logs found" />
        <Pagination page={page} totalCount={total} limit={LIMIT} hasNext={hasNext} onPageChange={setPage} />
      </div>

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Log a Call">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Lead ID *" placeholder="Paste lead UUID" error={errors.lead_id?.message} {...register('lead_id')} />
          <Input label="Called At *" type="datetime-local" error={errors.called_at?.message} {...register('called_at')} />
          <div className="grid grid-cols-2 gap-4">
            <Input label="Duration (min)" type="number" {...register('duration_minutes')} />
            <Select label="Direction" options={[{ value: 'outbound', label: 'Outbound' }, { value: 'inbound', label: 'Inbound' }]} {...register('direction')} />
          </div>
          <Select label="Outcome *" options={OUTCOME_OPTIONS} placeholder="Select outcome" error={errors.outcome?.message} {...register('outcome')} />
          <div>
            <label className="text-sm font-medium text-gray-700">Notes</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={3} {...register('notes')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Log Call</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
