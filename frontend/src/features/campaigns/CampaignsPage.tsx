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
import type { Campaign, PaginatedResponse } from '@/types';
import { formatDate, formatCurrency } from '@/utils/helpers';
import toast from 'react-hot-toast';

const schema = z.object({
  name: z.string().min(1, 'Name is required'),
  channel: z.string().min(1, 'Channel is required'),
  description: z.string().optional(),
  budget: z.coerce.number().optional(),
  target_leads: z.coerce.number().optional(),
  start_date: z.string().optional(),
  end_date: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

const CHANNEL_OPTIONS = [
  { value: 'google_ads', label: 'Google Ads' },
  { value: 'facebook', label: 'Facebook' },
  { value: 'instagram', label: 'Instagram' },
  { value: 'email', label: 'Email' },
  { value: 'cold_call', label: 'Cold Call' },
  { value: 'referral', label: 'Referral' },
  { value: 'walk_in', label: 'Walk In' },
  { value: 'other', label: 'Other' },
];

export default function CampaignsPage() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const LIMIT = 20;

  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchCampaigns() {
    setLoading(true);
    try {
      const res = await api.get<PaginatedResponse<Campaign>>(`/campaigns?page=${page}&limit=${LIMIT}`);
      setCampaigns(res.data.items);
      setTotal(res.data.total_count);
      setHasNext(res.data.has_next);
    } catch {
      toast.error('Failed to load campaigns');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { fetchCampaigns(); }, [page]);

  async function onSubmit(data: FormData) {
    try {
      await api.post('/campaigns', data);
      toast.success('Campaign created');
      setShowForm(false);
      reset();
      fetchCampaigns();
    } catch {
      toast.error('Failed to create campaign');
    }
  }

  const columns = [
    { key: 'name', header: 'Campaign', render: (r: Campaign) => <span className="font-medium text-gray-900">{r.name}</span> },
    { key: 'channel', header: 'Channel', render: (r: Campaign) => <span className="capitalize">{r.channel.replace('_', ' ')}</span> },
    { key: 'status', header: 'Status', render: (r: Campaign) => <Badge status={r.status} /> },
    { key: 'budget', header: 'Budget', render: (r: Campaign) => formatCurrency(r.budget) },
    { key: 'spent', header: 'Spent', render: (r: Campaign) => formatCurrency(r.spent) },
    { key: 'lead_count', header: 'Leads', render: (r: Campaign) => r.lead_count ?? 0 },
    { key: 'start_date', header: 'Start Date', render: (r: Campaign) => formatDate(r.start_date) },
  ];

  return (
    <div>
      <PageHeader
        title="Campaigns"
        subtitle={`${total} total campaigns`}
        action={
          <Button onClick={() => setShowForm(true)}>
            <Plus className="w-4 h-4" /> New Campaign
          </Button>
        }
      />

      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={campaigns} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No campaigns found" />
        <Pagination page={page} totalCount={total} limit={LIMIT} hasNext={hasNext} onPageChange={setPage} />
      </div>

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="New Campaign" size="lg">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Input label="Campaign Name *" error={errors.name?.message} {...register('name')} className="col-span-2" />
            <Select label="Channel *" options={CHANNEL_OPTIONS} placeholder="Select channel" error={errors.channel?.message} {...register('channel')} />
            <Input label="Budget (INR)" type="number" {...register('budget')} />
            <Input label="Target Leads" type="number" {...register('target_leads')} />
            <Input label="Start Date" type="date" {...register('start_date')} />
            <Input label="End Date" type="date" {...register('end_date')} />
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Description</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('description')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Create Campaign</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
