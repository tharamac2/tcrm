import { useEffect, useState } from 'react';
import { Phone, Search } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Table } from '@/components/ui/Table';
import { Badge } from '@/components/ui/Badge';
import { Pagination } from '@/components/shared/Pagination';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/utils/api';
import type { CallLog, Lead, PaginatedResponse } from '@/types';
import { formatDateTime } from '@/utils/helpers';
import { format } from 'date-fns';
import toast from 'react-hot-toast';

const schema = z.object({
  lead_id: z.string().min(1, 'Select a lead'),
  called_at: z.string().min(1, 'Date/time required'),
  duration_minutes: z.coerce.number().min(0).default(0),
  direction: z.string().default('outbound'),
  outcome: z.string().min(1, 'Select an outcome'),
  notes: z.string().optional(),
  next_action: z.string().optional(),
  follow_up_at: z.string().optional(),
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

const DIRECTION_OPTIONS = [
  { value: 'outbound', label: 'Outbound' },
  { value: 'inbound', label: 'Inbound' },
];

function LeadSearchDropdown({
  onChange,
  error,
}: {
  value?: string;
  onChange: (id: string, name: string) => void;
  error?: string;
}) {
  const [query, setQuery] = useState('');
  const [leads, setLeads] = useState<Lead[]>([]);
  const [open, setOpen] = useState(false);
  const [selectedName, setSelectedName] = useState('');
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    if (!query.trim()) { setLeads([]); return; }
    const t = setTimeout(async () => {
      setSearching(true);
      try {
        const res = await api.get<PaginatedResponse<Lead>>(`/leads/search?q=${encodeURIComponent(query)}&limit=10`);
        setLeads(res.data.items);
        setOpen(true);
      } catch {
        setLeads([]);
      } finally { setSearching(false); }
    }, 300);
    return () => clearTimeout(t);
  }, [query]);

  function select(lead: Lead) {
    onChange(lead.id, lead.contact_name);
    setSelectedName(lead.contact_name);
    setQuery('');
    setLeads([]);
    setOpen(false);
  }

  return (
    <div className="relative">
      <label className="text-sm font-medium text-gray-700 block mb-1">Lead *</label>
      {selectedName ? (
        <div className="flex items-center justify-between px-3 py-2 border border-gray-300 rounded-lg bg-gray-50">
          <span className="text-sm font-medium text-gray-900">{selectedName}</span>
          <button type="button" onClick={() => { setSelectedName(''); onChange('', ''); }}
            className="text-xs text-gray-400 hover:text-red-500 ml-2">Change</button>
        </div>
      ) : (
        <>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="text"
              value={query}
              onChange={e => setQuery(e.target.value)}
              onFocus={() => query && setOpen(true)}
              onBlur={() => setTimeout(() => setOpen(false), 200)}
              placeholder="Search lead by name, phone or email..."
              className={`block w-full rounded-lg border pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 ${error ? 'border-red-400 bg-red-50' : 'border-gray-300'}`}
            />
            {searching && <Spinner className="absolute right-3 top-1/2 -translate-y-1/2" size="sm" />}
          </div>
          {open && leads.length > 0 && (
            <div className="absolute z-20 mt-1 w-full bg-white border border-gray-200 rounded-xl shadow-xl overflow-hidden">
              {leads.map(lead => (
                <button key={lead.id} type="button" onMouseDown={() => select(lead)}
                  className="w-full flex items-start gap-3 px-4 py-3 hover:bg-primary-50 text-left transition-colors border-b border-gray-50 last:border-0">
                  <div>
                    <p className="text-sm font-semibold text-gray-900">{lead.contact_name}</p>
                    <p className="text-xs text-gray-500">
                      {lead.company_name && <span>{lead.company_name} · </span>}
                      {lead.phone ?? lead.email ?? 'No contact info'}
                    </p>
                  </div>
                  <Badge status={lead.status} />
                </button>
              ))}
            </div>
          )}
          {open && query && !searching && leads.length === 0 && (
            <div className="absolute z-20 mt-1 w-full bg-white border border-gray-200 rounded-xl shadow-xl px-4 py-3 text-sm text-gray-400">
              No leads found for "{query}"
            </div>
          )}
        </>
      )}
      {error && <p className="text-xs text-red-600 mt-1">{error}</p>}
    </div>
  );
}

export default function CallLogsPage() {
  const [logs, setLogs] = useState<CallLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const LIMIT = 20;

  const now = format(new Date(), "yyyy-MM-dd'T'HH:mm");

  const { register, handleSubmit, reset, setValue, watch, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      direction: 'outbound',
      duration_minutes: 0,
      called_at: now,
    },
  });

  const selectedLeadId = watch('lead_id');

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
      const payload: Record<string, unknown> = {
        ...data,
        called_at: new Date(data.called_at).toISOString(),
      };
      if (!data.follow_up_at) delete payload.follow_up_at;
      await api.post('/call-logs', payload);
      toast.success('Call logged successfully!');
      setShowForm(false);
      reset({ direction: 'outbound', duration_minutes: 0, called_at: format(new Date(), "yyyy-MM-dd'T'HH:mm") });
      fetchLogs();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } })
        .response?.data?.detail?.message ?? 'Failed to log call';
      toast.error(msg);
    }
  }

  const columns = [
    {
      key: 'lead_contact_name', header: 'Lead',
      render: (r: CallLog) => (
        <div>
          <p className="font-medium text-gray-900">{r.lead_contact_name ?? 'Unknown Lead'}</p>
        </div>
      ),
    },
    { key: 'telecaller_name', header: 'Telecaller', render: (r: CallLog) => r.telecaller_name ?? '—' },
    { key: 'called_at', header: 'Called At', render: (r: CallLog) => formatDateTime(r.called_at) },
    {
      key: 'direction', header: 'Direction',
      render: (r: CallLog) => (
        <span className={`text-xs font-medium capitalize px-2 py-0.5 rounded-full ${r.direction === 'inbound' ? 'bg-blue-100 text-blue-700' : 'bg-gray-100 text-gray-600'}`}>
          {r.direction}
        </span>
      ),
    },
    { key: 'duration_minutes', header: 'Duration', render: (r: CallLog) => `${r.duration_minutes} min` },
    {
      key: 'outcome', header: 'Outcome',
      render: (r: CallLog) => <Badge status={r.outcome} label={r.outcome.replace(/_/g, ' ')} />,
    },
    {
      key: 'notes', header: 'Notes',
      render: (r: CallLog) => r.notes
        ? <span className="text-xs text-gray-500 truncate max-w-xs block">{r.notes}</span>
        : <span className="text-gray-300">—</span>,
    },
  ];

  return (
    <div>
      <PageHeader
        title="Call Logs"
        subtitle={`${total} total calls`}
        action={
          <Button onClick={() => { setShowForm(true); setValue('called_at', format(new Date(), "yyyy-MM-dd'T'HH:mm")); }}>
            <Phone className="w-4 h-4" /> Log a Call
          </Button>
        }
      />

      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table
          columns={columns}
          data={logs}
          loading={loading}
          keyExtractor={(r) => r.id}
          emptyMessage="No call logs yet. Log your first call!"
        />
        <Pagination page={page} totalCount={total} limit={LIMIT} hasNext={hasNext} onPageChange={setPage} />
      </div>

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Log a Call" size="lg">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">

          {/* Lead search */}
          <LeadSearchDropdown
            value={selectedLeadId}
            onChange={(id) => setValue('lead_id', id, { shouldValidate: true })}
            error={errors.lead_id?.message}
          />

          {/* Date/time + direction row */}
          <div className="grid grid-cols-2 gap-4">
            <Input
              label="Called At *"
              type="datetime-local"
              error={errors.called_at?.message}
              {...register('called_at')}
            />
            <Select
              label="Direction"
              options={DIRECTION_OPTIONS}
              {...register('direction')}
            />
          </div>

          {/* Duration + outcome row */}
          <div className="grid grid-cols-2 gap-4">
            <Input
              label="Duration (minutes)"
              type="number"
              min="0"
              placeholder="0"
              {...register('duration_minutes')}
            />
            <Select
              label="Outcome *"
              options={OUTCOME_OPTIONS}
              placeholder="Select outcome..."
              error={errors.outcome?.message}
              {...register('outcome')}
            />
          </div>

          {/* Notes */}
          <div>
            <label className="text-sm font-medium text-gray-700">Call Notes</label>
            <textarea
              className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 resize-none"
              rows={3}
              placeholder="What was discussed? Any key points..."
              {...register('notes')}
            />
          </div>

          {/* Next action + follow-up */}
          <div className="grid grid-cols-2 gap-4">
            <Input
              label="Next Action"
              placeholder="e.g. Send proposal"
              {...register('next_action')}
            />
            <Input
              label="Follow-up Date"
              type="datetime-local"
              {...register('follow_up_at')}
            />
          </div>

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={isSubmitting}>
              <Phone className="w-4 h-4" /> Save Call Log
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
