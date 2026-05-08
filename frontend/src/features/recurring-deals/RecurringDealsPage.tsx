import { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Table } from '@/components/ui/Table';
import { Badge } from '@/components/ui/Badge';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Card } from '@/components/ui/Card';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { formatDate, formatCurrency } from '@/utils/helpers';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface RecurringDeal { id: string; title: string; amount: string; frequency: string; status: string; next_billing: string | null; times_billed: number; currency: string; }

const schema = z.object({
  title: z.string().min(1), amount: z.coerce.number().min(1), frequency: z.string(),
  start_date: z.string().min(1), end_date: z.string().optional(), notes: z.string().optional(),
});
type FormData = z.infer<typeof schema>;

const FREQ_OPTIONS = [{ value: 'monthly', label: 'Monthly' }, { value: 'quarterly', label: 'Quarterly' }, { value: 'semi_annual', label: 'Semi-Annual' }, { value: 'annual', label: 'Annual' }];

export default function RecurringDealsPage() {
  const [deals, setDeals] = useState<RecurringDeal[]>([]);
  const [mrr, setMrr] = useState(0);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema), defaultValues: { frequency: 'monthly' } });

  async function fetchDeals() {
    const res = await api.get<{ items: RecurringDeal[]; mrr: number }>('/recurring-deals').finally(() => setLoading(false));
    setDeals(res.data.items); setMrr(res.data.mrr);
  }
  useEffect(() => { fetchDeals(); }, []);

  async function onSubmit(data: FormData) {
    try { await api.post('/recurring-deals', data); toast.success('Recurring deal created'); setShowForm(false); reset(); fetchDeals(); }
    catch { toast.error('Failed'); }
  }

  const columns = [
    { key: 'title', header: 'Title', render: (r: RecurringDeal) => <span className="font-medium">{r.title}</span> },
    { key: 'amount', header: 'Amount', render: (r: RecurringDeal) => <span className="font-semibold">{formatCurrency(r.amount)}</span> },
    { key: 'frequency', header: 'Frequency', render: (r: RecurringDeal) => <span className="capitalize">{r.frequency.replace('_', ' ')}</span> },
    { key: 'next_billing', header: 'Next Billing', render: (r: RecurringDeal) => formatDate(r.next_billing) },
    { key: 'times_billed', header: 'Billed', render: (r: RecurringDeal) => <span>{r.times_billed}x</span> },
    { key: 'status', header: 'Status', render: (r: RecurringDeal) => <Badge status={r.status} /> },
  ];

  return (
    <div>
      <PageHeader title="Recurring Deals" subtitle="Subscriptions and recurring revenue"
        action={<Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> New Recurring Deal</Button>}
      />
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <Card><p className="text-sm text-gray-500">Monthly Recurring Revenue</p><p className="text-2xl font-bold text-primary-600 mt-1">{formatCurrency(mrr)}</p></Card>
        <Card><p className="text-sm text-gray-500">Active Subscriptions</p><p className="text-2xl font-bold mt-1">{deals.filter(d => d.status === 'active').length}</p></Card>
        <Card><p className="text-sm text-gray-500">Annual Run Rate</p><p className="text-2xl font-bold text-green-600 mt-1">{formatCurrency(mrr * 12)}</p></Card>
      </div>
      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={deals} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No recurring deals" />
      </div>

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="New Recurring Deal">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Title *" error={errors.title?.message} {...register('title')} />
          <div className="grid grid-cols-2 gap-4">
            <Input label="Amount (INR) *" type="number" error={errors.amount?.message} {...register('amount')} />
            <Select label="Frequency" options={FREQ_OPTIONS} {...register('frequency')} />
            <Input label="Start Date *" type="date" error={errors.start_date?.message} {...register('start_date')} />
            <Input label="End Date" type="date" {...register('end_date')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Create</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
