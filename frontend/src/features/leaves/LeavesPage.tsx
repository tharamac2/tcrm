import React, { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Table } from '@/components/ui/Table';
import { Badge } from '@/components/ui/Badge';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useAuth } from '@/hooks/useAuth';
import { formatDate } from '@/utils/helpers';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Leave { id: string; user_id: string; leave_type: string; from_date: string; to_date: string; days: number; reason: string; status: string; employee_name: string; }
interface Balance { casual_total: number; casual_used: number; sick_total: number; sick_used: number; earned_total: number; earned_used: number; }

const schema = z.object({
  leave_type: z.string().min(1), from_date: z.string().min(1), to_date: z.string().min(1), reason: z.string().min(10),
});
type FormData = z.infer<typeof schema>;

const LEAVE_TYPES = [
  { value: 'casual', label: 'Casual Leave' }, { value: 'sick', label: 'Sick Leave' },
  { value: 'earned', label: 'Earned Leave' }, { value: 'unpaid', label: 'Unpaid Leave' },
  { value: 'maternity', label: 'Maternity Leave' }, { value: 'paternity', label: 'Paternity Leave' },
];

export default function LeavesPage() {
  const { user } = useAuth();
  const [leaves, setLeaves] = useState<Leave[]>([]);
  const [balance, setBalance] = useState<Balance | null>(null);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchData() {
    const [lr, br] = await Promise.all([api.get<{ items: Leave[] }>('/leaves'), api.get<Balance>('/leaves/balance')]);
    setLeaves(lr.data.items); setBalance(br.data); setLoading(false);
  }
  useEffect(() => { fetchData(); }, []);

  async function onSubmit(data: FormData) {
    try { await api.post('/leaves', data); toast.success('Leave applied'); setShowForm(false); reset(); fetchData(); }
    catch (err: unknown) { toast.error((err as { response?: { data?: { detail?: { message?: string } } } }).response?.data?.detail?.message ?? 'Failed'); }
  }

  async function reviewLeave(id: string, status: 'approved' | 'rejected') {
    await api.post(`/leaves/${id}/review`, { status });
    toast.success(`Leave ${status}`); fetchData();
  }

  const canReview = (user?.hierarchy_level ?? 0) >= 2;

  type Col = { key: string; header: string; render: (r: Leave) => React.ReactNode };
  const columns: Col[] = [
    { key: 'employee_name', header: 'Employee', render: (r) => <span className="font-medium">{r.employee_name}</span> },
    { key: 'leave_type', header: 'Type', render: (r) => <span className="capitalize">{r.leave_type.replace('_', ' ')}</span> },
    { key: 'from_date', header: 'From', render: (r) => formatDate(r.from_date) },
    { key: 'to_date', header: 'To', render: (r) => formatDate(r.to_date) },
    { key: 'days', header: 'Days', render: (r) => <span className="font-semibold">{r.days}</span> },
    { key: 'status', header: 'Status', render: (r) => <Badge status={r.status} /> },
    ...(canReview ? [{ key: 'actions', header: '', render: (r: Leave) => r.status === 'pending' ? (
      <div className="flex gap-1">
        <Button size="sm" variant="primary" onClick={(e) => { e.stopPropagation(); reviewLeave(r.id, 'approved'); }}>Approve</Button>
        <Button size="sm" variant="danger" onClick={(e) => { e.stopPropagation(); reviewLeave(r.id, 'rejected'); }}>Reject</Button>
      </div>
    ) : null }] : []),
  ];

  return (
    <div>
      <PageHeader title="Leave Management" subtitle="Apply and manage leave requests"
        action={<Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> Apply Leave</Button>}
      />

      {balance && (
        <div className="grid grid-cols-3 gap-4 mb-6">
          {[{ label: 'Casual', total: balance.casual_total, used: balance.casual_used }, { label: 'Sick', total: balance.sick_total, used: balance.sick_used }, { label: 'Earned', total: balance.earned_total, used: balance.earned_used }].map(({ label, total, used }) => (
            <Card key={label} padding>
              <p className="text-sm font-medium text-gray-500">{label} Leave</p>
              <div className="flex items-baseline gap-1 mt-1">
                <span className="text-2xl font-bold text-primary-600">{total - used}</span>
                <span className="text-sm text-gray-400">/ {total} days</span>
              </div>
              <div className="mt-2 h-1.5 bg-gray-100 rounded-full"><div className="h-full bg-primary-500 rounded-full" style={{ width: `${Math.min(used / total * 100, 100)}%` }} /></div>
            </Card>
          ))}
        </div>
      )}

      {loading ? <div className="flex justify-center py-8"><Spinner /></div> : (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200">
          <Table columns={columns} data={leaves} loading={false} keyExtractor={(r) => r.id} emptyMessage="No leave requests" />
        </div>
      )}

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Apply for Leave">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Select label="Leave Type *" options={LEAVE_TYPES} placeholder="Select type" error={errors.leave_type?.message} {...register('leave_type')} />
          <div className="grid grid-cols-2 gap-4">
            <Input label="From Date *" type="date" error={errors.from_date?.message} {...register('from_date')} />
            <Input label="To Date *" type="date" error={errors.to_date?.message} {...register('to_date')} />
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Reason *</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={3} {...register('reason')} />
            {errors.reason && <p className="text-xs text-red-600 mt-1">{errors.reason.message}</p>}
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Submit Request</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
