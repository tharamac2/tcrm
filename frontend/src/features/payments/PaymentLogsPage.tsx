import { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Table } from '@/components/ui/Table';
import { Badge } from '@/components/ui/Badge';
import { Card } from '@/components/ui/Card';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { formatDateTime, formatCurrency } from '@/utils/helpers';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface PayLog { id: string; deal_id: string; deal_title: string; gateway: string; amount: string; status: string; payment_method: string | null; paid_at: string; }
interface Summary { total_collected: number; by_gateway: Record<string, number>; }

const schema = z.object({
  deal_id: z.string().min(1), gateway: z.string().min(1), amount: z.coerce.number().min(1),
  gateway_payment_id: z.string().optional(), payment_method: z.string().optional(), notes: z.string().optional(),
  paid_at: z.string().optional(),
});
type FormData = z.infer<typeof schema>;

const GATEWAYS = [
  { value: 'razorpay', label: 'Razorpay' }, { value: 'stripe', label: 'Stripe' },
  { value: 'upi', label: 'UPI' }, { value: 'bank_transfer', label: 'Bank Transfer' },
  { value: 'cheque', label: 'Cheque' }, { value: 'cash', label: 'Cash' }, { value: 'manual', label: 'Manual Entry' },
];

export default function PaymentLogsPage() {
  const [logs, setLogs] = useState<PayLog[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema), defaultValues: { gateway: 'manual' } });

  async function fetchData() {
    const [logsRes, summaryRes] = await Promise.all([api.get<{ items: PayLog[] }>('/payment-logs'), api.get<Summary>('/payment-logs/summary')]);
    setLogs(logsRes.data.items); setSummary(summaryRes.data); setLoading(false);
  }
  useEffect(() => { fetchData(); }, []);

  async function onSubmit(data: FormData) {
    try { await api.post('/payment-logs', data); toast.success('Payment recorded'); setShowForm(false); reset(); fetchData(); }
    catch (err: unknown) { toast.error((err as { response?: { data?: { detail?: { message?: string } } } }).response?.data?.detail?.message ?? 'Failed'); }
  }

  const columns = [
    { key: 'deal_title', header: 'Deal', render: (r: PayLog) => <span className="font-medium">{r.deal_title}</span> },
    { key: 'gateway', header: 'Gateway', render: (r: PayLog) => <span className="capitalize">{r.gateway.replace('_', ' ')}</span> },
    { key: 'amount', header: 'Amount', render: (r: PayLog) => <span className="font-semibold text-green-600">{formatCurrency(r.amount)}</span> },
    { key: 'status', header: 'Status', render: (r: PayLog) => <Badge status={r.status} /> },
    { key: 'payment_method', header: 'Method', render: (r: PayLog) => r.payment_method ?? '—' },
    { key: 'paid_at', header: 'Paid At', render: (r: PayLog) => formatDateTime(r.paid_at) },
  ];

  return (
    <div>
      <PageHeader title="Payment Logs" subtitle="Track all payment transactions"
        action={<Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> Record Payment</Button>}
      />
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <Card><p className="text-sm text-gray-500">Total Collected</p><p className="text-xl font-bold text-green-600 mt-1">{formatCurrency(summary.total_collected)}</p></Card>
          {Object.entries(summary.by_gateway).slice(0, 3).map(([gw, amt]) => (
            <Card key={gw}><p className="text-sm text-gray-500 capitalize">{gw.replace('_', ' ')}</p><p className="text-xl font-bold mt-1">{formatCurrency(amt)}</p></Card>
          ))}
        </div>
      )}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={logs} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No payment logs" />
      </div>

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Record Payment">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Deal ID *" placeholder="Paste deal UUID" error={errors.deal_id?.message} {...register('deal_id')} />
          <div className="grid grid-cols-2 gap-4">
            <Input label="Amount (INR) *" type="number" error={errors.amount?.message} {...register('amount')} />
            <Select label="Gateway" options={GATEWAYS} {...register('gateway')} />
            <Input label="Gateway Payment ID" placeholder="e.g. pay_XXXXXX" {...register('gateway_payment_id')} />
            <Input label="Payment Method" placeholder="UPI, Card, etc." {...register('payment_method')} />
          </div>
          <Input label="Payment Date & Time" type="datetime-local" {...register('paid_at')} />
          <div>
            <label className="text-sm font-medium text-gray-700">Notes</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('notes')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Record Payment</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
