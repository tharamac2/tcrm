import { useEffect, useState } from 'react';
import { Plus, Download, PenTool } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Table } from '@/components/ui/Table';
import { Badge } from '@/components/ui/Badge';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';

import { useForm, useFieldArray } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/utils/api';
import { formatDate } from '@/utils/helpers';
import toast from 'react-hot-toast';

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';
interface Quote { id: string; quote_number: string; title: string; client_name: string; client_email: string | null; total: string; status: string; valid_until: string | null; created_at: string; }

const itemSchema = z.object({ description: z.string().min(1), qty: z.coerce.number().min(1).default(1), unit_price: z.coerce.number().min(0) });
const schema = z.object({
  title: z.string().min(1), client_name: z.string().min(1), client_email: z.string().email().optional().or(z.literal('')),
  client_phone: z.string().optional(), items: z.array(itemSchema).min(1, 'Add at least one item'),
  tax_percent: z.coerce.number().default(0), discount: z.coerce.number().default(0),
  valid_until: z.string().optional(), notes: z.string().optional(), terms: z.string().optional(),
});
type FormData = z.infer<typeof schema>;

export default function QuotationsPage() {
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const { register, handleSubmit, control, reset, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(schema), defaultValues: { items: [{ description: '', qty: 1, unit_price: 0 }] },
  });
  const { fields, append, remove } = useFieldArray({ control, name: 'items' });

  async function fetchQuotes() {
    setLoading(true);
    const res = await api.get<{ items: Quote[] }>('/quotations').finally(() => setLoading(false));
    setQuotes(res.data.items);
  }

  async function requestSignature(quoteId: string, clientEmail: string, clientName: string) {
    try {
      const res = await api.post<{ sign_url: string }>('/esignatures', {
        entity_type: 'quotation', entity_id: quoteId,
        signer_name: clientName, signer_email: clientEmail,
      });
      const signUrl = `${window.location.origin}${res.data.sign_url}`;
      await navigator.clipboard.writeText(signUrl);
      toast.success('Signature link copied to clipboard!');
    } catch { toast.error('Failed to create signature request'); }
  }

  useEffect(() => { fetchQuotes(); }, []);

  async function onSubmit(data: FormData) {
    try { await api.post('/quotations', data); toast.success('Quotation created'); setShowForm(false); reset(); fetchQuotes(); }
    catch { toast.error('Failed'); }
  }

  function downloadPdf(id: string, qn: string) {
    const token = localStorage.getItem('access_token');
    const url = `${BASE_URL}/api/v1/quotations/${id}/pdf`;
    fetch(url, { headers: { Authorization: `Bearer ${token ?? ''}` } })
      .then((r) => r.blob())
      .then((blob) => {
        const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `${qn}.pdf`; a.click();
      });
  }

  const columns = [
    { key: 'quote_number', header: 'Quote #', render: (r: Quote) => <span className="font-mono text-xs font-semibold">{r.quote_number}</span> },
    { key: 'title', header: 'Title', render: (r: Quote) => <span className="font-medium">{r.title}</span> },
    { key: 'client_name', header: 'Client', render: (r: Quote) => r.client_name },
    { key: 'total', header: 'Total', render: (r: Quote) => <span className="font-semibold">₹{parseFloat(r.total).toLocaleString('en-IN')}</span> },
    { key: 'status', header: 'Status', render: (r: Quote) => <Badge status={r.status} /> },
    { key: 'valid_until', header: 'Valid Until', render: (r: Quote) => formatDate(r.valid_until) },
    { key: 'actions', header: '', render: (r: Quote) => (
      <div className="flex gap-1" onClick={e => e.stopPropagation()}>
        <Button size="sm" variant="ghost" onClick={() => downloadPdf(r.id, r.quote_number)}>
          <Download className="w-3.5 h-3.5" /> PDF
        </Button>
        <button title="Request e-Signature (copies link)"
          onClick={() => requestSignature(r.id, r.client_email ?? '', r.client_name)}
          className="p-1.5 text-gray-400 hover:text-primary-600 transition-colors">
          <PenTool className="w-3.5 h-3.5" />
        </button>
      </div>
    )},
  ];

  return (
    <div>
      <PageHeader title="Quotations" subtitle={`${quotes.length} total`}
        action={<Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> New Quotation</Button>}
      />
      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={quotes} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No quotations yet" />
      </div>

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="New Quotation" size="xl">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Input label="Title *" error={errors.title?.message} {...register('title')} className="col-span-2" />
            <Input label="Client Name *" error={errors.client_name?.message} {...register('client_name')} />
            <Input label="Client Email" {...register('client_email')} />
            <Input label="Client Phone" {...register('client_phone')} />
            <Input label="Valid Until" type="date" {...register('valid_until')} />
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <p className="text-sm font-medium text-gray-700">Line Items</p>
              <button type="button" onClick={() => append({ description: '', qty: 1, unit_price: 0 })} className="text-xs text-primary-600 hover:text-primary-800 font-medium">+ Add Item</button>
            </div>
            {fields.map((field, i) => (
              <div key={field.id} className="grid grid-cols-12 gap-2 mb-2 items-start">
                <div className="col-span-6"><Input placeholder="Description" {...register(`items.${i}.description`)} /></div>
                <div className="col-span-2"><Input placeholder="Qty" type="number" {...register(`items.${i}.qty`)} /></div>
                <div className="col-span-3"><Input placeholder="Unit Price" type="number" {...register(`items.${i}.unit_price`)} /></div>
                <div className="col-span-1 pt-2">
                  {fields.length > 1 && <button type="button" onClick={() => remove(i)} className="text-red-400 hover:text-red-600 text-lg leading-none">x</button>}
                </div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-3 gap-4">
            <Input label="Tax %" type="number" {...register('tax_percent')} />
            <Input label="Discount (INR)" type="number" {...register('discount')} />
          </div>

          <div>
            <label className="text-sm font-medium text-gray-700">Notes</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('notes')} />
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Terms & Conditions</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('terms')} />
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Create & Save</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
