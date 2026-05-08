import { useEffect, useState } from 'react';
import { Plus, Download } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Table } from '@/components/ui/Table';
import { Badge } from '@/components/ui/Badge';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { formatDate, formatCurrency } from '@/utils/helpers';
import api from '@/utils/api';
import toast from 'react-hot-toast';

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';
interface Proposal { id: string; proposal_number: string; title: string; client_name: string; total_value: string; status: string; valid_until: string | null; created_at: string; }

const schema = z.object({
  title: z.string().min(1), client_name: z.string().min(1), client_company: z.string().optional(),
  executive_summary: z.string().optional(), scope_of_work: z.string().optional(), timeline: z.string().optional(),
  total_value: z.coerce.number().default(0), valid_until: z.string().optional(), terms: z.string().optional(),
});
type FormData = z.infer<typeof schema>;

export default function ProposalsPage() {
  const [proposals, setProposals] = useState<Proposal[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchProposals() {
    const res = await api.get<{ items: Proposal[] }>('/proposals').finally(() => setLoading(false));
    setProposals(res.data.items);
  }
  useEffect(() => { fetchProposals(); }, []);

  async function onSubmit(data: FormData) {
    try { await api.post('/proposals', data); toast.success('Proposal created'); setShowForm(false); reset(); fetchProposals(); }
    catch { toast.error('Failed'); }
  }

  function downloadPdf(id: string, num: string) {
    const token = localStorage.getItem('access_token');
    fetch(`${BASE_URL}/api/v1/proposals/${id}/pdf`, { headers: { Authorization: `Bearer ${token ?? ''}` } })
      .then(r => r.blob()).then(blob => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `${num}.pdf`; a.click(); });
  }

  const columns = [
    { key: 'proposal_number', header: 'Proposal #', render: (r: Proposal) => <span className="font-mono text-xs font-semibold">{r.proposal_number}</span> },
    { key: 'title', header: 'Title', render: (r: Proposal) => <span className="font-medium">{r.title}</span> },
    { key: 'client_name', header: 'Client', render: (r: Proposal) => r.client_name },
    { key: 'total_value', header: 'Value', render: (r: Proposal) => <span className="font-semibold">{formatCurrency(r.total_value)}</span> },
    { key: 'status', header: 'Status', render: (r: Proposal) => <Badge status={r.status} /> },
    { key: 'valid_until', header: 'Valid Until', render: (r: Proposal) => formatDate(r.valid_until) },
    { key: 'actions', header: '', render: (r: Proposal) => (
      <Button size="sm" variant="ghost" onClick={(e) => { e.stopPropagation(); downloadPdf(r.id, r.proposal_number); }}>
        <Download className="w-3.5 h-3.5" /> PDF
      </Button>
    )},
  ];

  return (
    <div>
      <PageHeader title="Proposals" subtitle={`${proposals.length} total proposals`}
        action={<Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> New Proposal</Button>}
      />
      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={proposals} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No proposals yet" />
      </div>

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="New Proposal" size="xl">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Input label="Proposal Title *" error={errors.title?.message} {...register('title')} />
            <Input label="Client Name *" error={errors.client_name?.message} {...register('client_name')} />
            <Input label="Client Company" {...register('client_company')} />
            <Input label="Total Value (INR)" type="number" {...register('total_value')} />
            <Input label="Valid Until" type="date" {...register('valid_until')} />
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Executive Summary</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={3} {...register('executive_summary')} />
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Scope of Work</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={3} {...register('scope_of_work')} />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-sm font-medium text-gray-700">Timeline</label>
              <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('timeline')} />
            </div>
            <div>
              <label className="text-sm font-medium text-gray-700">Terms & Conditions</label>
              <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('terms')} />
            </div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Create Proposal</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
