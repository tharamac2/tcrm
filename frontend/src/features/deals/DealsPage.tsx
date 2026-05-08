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
import type { Deal, PaginatedResponse } from '@/types';
import { formatDate, formatCurrency } from '@/utils/helpers';
import { FilterBar } from '@/components/shared/FilterBar';
import toast from 'react-hot-toast';

const schema = z.object({
  title: z.string().min(1, 'Title required'),
  stage: z.string().default('enquiry'),
  value: z.coerce.number().default(0),
  currency: z.string().default('INR'),
  payment_status: z.string().default('pending'),
  description: z.string().optional(),
  expected_close: z.string().optional(),
  probability: z.coerce.number().min(0).max(100).optional(),
});

type FormData = z.infer<typeof schema>;

const STAGE_OPTIONS = [
  { value: 'enquiry', label: 'Enquiry' },
  { value: 'quotation', label: 'Quotation' },
  { value: 'negotiation', label: 'Negotiation' },
  { value: 'order_confirmed', label: 'Order Confirmed' },
  { value: 'invoiced', label: 'Invoiced' },
  { value: 'payment_received', label: 'Payment Received' },
  { value: 'closed_lost', label: 'Closed Lost' },
];

const PAYMENT_OPTIONS = [
  { value: 'pending', label: 'Pending' },
  { value: 'partial', label: 'Partial' },
  { value: 'paid', label: 'Paid' },
  { value: 'overdue', label: 'Overdue' },
];

export default function DealsPage() {
  const [deals, setDeals] = useState<Deal[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [stageFilter, setStageFilter] = useState('');
  const [paymentFilter, setPaymentFilter] = useState('');
  const LIMIT = 20;

  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { stage: 'enquiry', currency: 'INR', payment_status: 'pending' },
  });

  async function fetchDeals() {
    setLoading(true);
    try {
      const params = new URLSearchParams({ page: String(page), limit: String(LIMIT) });
      if (stageFilter) params.set('stage', stageFilter);
      if (paymentFilter) params.set('payment_status', paymentFilter);
      const res = await api.get<PaginatedResponse<Deal>>(`/deals?${params}`);
      setDeals(res.data.items);
      setTotal(res.data.total_count);
      setHasNext(res.data.has_next);
    } catch {
      toast.error('Failed to load deals');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { fetchDeals(); }, [page, stageFilter, paymentFilter]);

  async function onSubmit(data: FormData) {
    try {
      await api.post('/deals', data);
      toast.success('Deal created');
      setShowForm(false);
      reset();
      fetchDeals();
    } catch {
      toast.error('Failed to create deal');
    }
  }

  const columns = [
    { key: 'title', header: 'Deal', render: (r: Deal) => <span className="font-medium text-gray-900">{r.title}</span> },
    { key: 'stage', header: 'Stage', render: (r: Deal) => <Badge status={r.stage} label={r.stage.replace(/_/g, ' ')} /> },
    { key: 'value', header: 'Value', render: (r: Deal) => formatCurrency(r.value) },
    { key: 'payment_status', header: 'Payment', render: (r: Deal) => <Badge status={r.payment_status} label={r.payment_status.replace('_', ' ')} /> },
    { key: 'invoice_number', header: 'Invoice', render: (r: Deal) => r.invoice_number ?? '—' },
    { key: 'payment_due_date', header: 'Due Date', render: (r: Deal) => formatDate(r.payment_due_date) },
    { key: 'owner_name', header: 'Owner', render: (r: Deal) => r.owner_name ?? '—' },
  ];

  return (
    <div>
      <PageHeader
        title="Deals"
        subtitle={`${total} total deals`}
        action={
          <Button onClick={() => setShowForm(true)}>
            <Plus className="w-4 h-4" /> New Deal
          </Button>
        }
      />

      <div className="flex flex-wrap gap-3 mb-4">
        <FilterBar
          filters={[
            { key: 'stage', label: 'All Stages', value: stageFilter, options: STAGE_OPTIONS, onChange: (v) => { setStageFilter(v); setPage(1); } },
            { key: 'payment', label: 'Payment Status', value: paymentFilter, options: PAYMENT_OPTIONS, onChange: (v) => { setPaymentFilter(v); setPage(1); } },
          ]}
        />
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={deals} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No deals found" />
        <Pagination page={page} totalCount={total} limit={LIMIT} hasNext={hasNext} onPageChange={setPage} />
      </div>

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="New Deal" size="lg">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Deal Title *" error={errors.title?.message} {...register('title')} />
          <div className="grid grid-cols-2 gap-4">
            <Select label="Stage" options={STAGE_OPTIONS} {...register('stage')} />
            <Input label="Value (INR)" type="number" {...register('value')} />
            <Select label="Payment Status" options={PAYMENT_OPTIONS} {...register('payment_status')} />
            <Input label="Expected Close" type="date" {...register('expected_close')} />
            <Input label="Probability (%)" type="number" {...register('probability')} />
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Description</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('description')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Create Deal</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
