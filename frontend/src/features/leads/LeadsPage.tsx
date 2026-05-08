import { useEffect, useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, Upload, Download } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Table } from '@/components/ui/Table';
import { Badge } from '@/components/ui/Badge';
import { Pagination } from '@/components/shared/Pagination';
import { Modal } from '@/components/ui/Modal';
import { FilterBar } from '@/components/shared/FilterBar';
import { Select } from '@/components/ui/Select';
import LeadForm from './LeadForm';
import api from '@/utils/api';
import type { Lead, PaginatedResponse } from '@/types';
import { formatDate } from '@/utils/helpers';
import { useAuth } from '@/hooks/useAuth';
import toast from 'react-hot-toast';

const STATUS_OPTIONS = [
  { value: 'new', label: 'New' }, { value: 'contacted', label: 'Contacted' },
  { value: 'interested', label: 'Interested' }, { value: 'not_interested', label: 'Not Interested' },
  { value: 'converted', label: 'Converted' }, { value: 'lost', label: 'Lost' },
];

function ScoreBadge({ score }: { score: number }) {
  const color = score >= 70 ? 'bg-green-100 text-green-800' : score >= 40 ? 'bg-yellow-100 text-yellow-800' : 'bg-gray-100 text-gray-600';
  const label = score >= 70 ? 'Hot' : score >= 40 ? 'Warm' : 'Cold';
  return <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${color}`}>{score} {label}</span>;
}

export default function LeadsPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [scores, setScores] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [statusFilter, setStatusFilter] = useState('');
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [bulkAction, setBulkAction] = useState('');
  const [bulkLoading, setBulkLoading] = useState(false);
  const [importing, setImporting] = useState(false);
  const LIMIT = 20;

  async function fetchLeads() {
    setLoading(true);
    try {
      const params = new URLSearchParams({ page: String(page), limit: String(LIMIT) });
      if (statusFilter) params.set('status', statusFilter);
      const res = await api.get<PaginatedResponse<Lead>>(`/leads?${params}`);
      setLeads(res.data.items);
      setTotal(res.data.total_count);
      setHasNext(res.data.has_next);
    } catch { toast.error('Failed to load leads'); }
    finally { setLoading(false); }
  }

  useEffect(() => { fetchLeads(); }, [page, statusFilter]);

  useEffect(() => {
    if (leads.length === 0) return;
    const map: Record<string, number> = {};
    Promise.all(leads.map(async (lead) => {
      try { const r = await api.get<{ score: number }>(`/leads/${lead.id}/score`); map[lead.id] = r.data.score; }
      catch { map[lead.id] = 0; }
    })).then(() => setScores({ ...map }));
  }, [leads]);

  function toggleSelect(id: string) {
    setSelected((prev) => { const n = new Set(prev); n.has(id) ? n.delete(id) : n.add(id); return n; });
  }
  function toggleAll() {
    setSelected(selected.size === leads.length ? new Set() : new Set(leads.map((l) => l.id)));
  }

  async function applyBulkAction() {
    if (!bulkAction || selected.size === 0) return;
    setBulkLoading(true);
    try {
      const ids = [...selected];
      if (bulkAction === 'delete') {
        await api.post('/bulk/leads/delete', { lead_ids: ids }); toast.success(`${ids.length} leads deleted`);
      } else if (bulkAction.startsWith('status:')) {
        await api.post('/bulk/leads/status', { lead_ids: ids, status: bulkAction.split(':')[1] }); toast.success('Status updated');
      } else if (bulkAction.startsWith('priority:')) {
        await api.post('/bulk/leads/priority', { lead_ids: ids, priority: bulkAction.split(':')[1] }); toast.success('Priority updated');
      }
      setSelected(new Set()); setBulkAction(''); fetchLeads();
    } catch { toast.error('Bulk action failed'); }
    finally { setBulkLoading(false); }
  }

  async function handleFileImport(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]; if (!file) return;
    setImporting(true);
    try {
      const form = new FormData(); form.append('file', file);
      const endpoint = file.name.endsWith('.csv') ? '/imports/leads/csv' : '/imports/leads/excel';
      const res = await api.post<{ imported: number; skipped_duplicates: number }>(endpoint, form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      toast.success(`Imported ${res.data.imported} leads. Duplicates skipped: ${res.data.skipped_duplicates}`);
      fetchLeads();
    } catch { toast.error('Import failed'); }
    finally { setImporting(false); e.target.value = ''; }
  }

  async function downloadTemplate() {
    const res = await api.get<{ columns: string[] }>('/imports/leads/template');
    const csv = res.data.columns.join(',') + '\nJohn Doe,Acme Corp,john@acme.com,9876543210,cold_call,new,medium,Notes';
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
    a.download = 'leads_template.csv';
    a.click();
  }

  const bulkOptions = [
    { value: 'status:new', label: 'Set Status: New' }, { value: 'status:contacted', label: 'Set Status: Contacted' },
    { value: 'status:interested', label: 'Set Status: Interested' }, { value: 'status:converted', label: 'Set Status: Converted' },
    { value: 'priority:high', label: 'Set Priority: High' }, { value: 'priority:medium', label: 'Set Priority: Medium' },
    { value: 'priority:low', label: 'Set Priority: Low' },
    ...(user && user.hierarchy_level >= 3 ? [{ value: 'delete', label: 'Delete Selected' }] : []),
  ];

  const columns = [
    { key: 'select', header: '', render: (r: Lead) => (
      <input type="checkbox" checked={selected.has(r.id)} onChange={() => toggleSelect(r.id)}
        onClick={(e) => e.stopPropagation()} className="w-4 h-4 rounded" />
    )},
    { key: 'contact_name', header: 'Contact', render: (r: Lead) => <span className="font-medium">{r.contact_name}</span> },
    { key: 'company_name', header: 'Company', render: (r: Lead) => r.company_name ?? '—' },
    { key: 'source', header: 'Source', render: (r: Lead) => <span className="capitalize text-xs">{r.source.replace('_', ' ')}</span> },
    { key: 'status', header: 'Status', render: (r: Lead) => <Badge status={r.status} /> },
    { key: 'priority', header: 'Priority', render: (r: Lead) => <Badge status={r.priority} /> },
    { key: 'score', header: 'Score', render: (r: Lead) => <ScoreBadge score={scores[r.id] ?? 0} /> },
    { key: 'assignee_name', header: 'Assigned To', render: (r: Lead) => r.assignee_name ?? '—' },
    { key: 'next_follow_up', header: 'Follow-up', render: (r: Lead) => formatDate(r.next_follow_up) },
  ];

  return (
    <div>
      <PageHeader title="Leads" subtitle={`${total} total leads`}
        action={<div className="flex gap-2">
          <Button variant="secondary" size="sm" onClick={downloadTemplate}><Download className="w-4 h-4" /> Template</Button>
          <Button variant="secondary" size="sm" loading={importing} onClick={() => fileInputRef.current?.click()}>
            <Upload className="w-4 h-4" /> Import
          </Button>
          <input ref={fileInputRef} type="file" accept=".csv,.xlsx" className="hidden" onChange={handleFileImport} />
          <Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> Add Lead</Button>
        </div>}
      />
      <div className="flex flex-wrap items-center gap-3 mb-4">
        <FilterBar filters={[{ key: 'status', label: 'All Statuses', value: statusFilter, options: STATUS_OPTIONS, onChange: (v) => { setStatusFilter(v); setPage(1); } }]} />
        {selected.size > 0 && (
          <div className="flex items-center gap-2 ml-auto">
            <span className="text-sm font-medium text-gray-500">{selected.size} selected</span>
            <Select options={bulkOptions} value={bulkAction} onChange={(e) => setBulkAction(e.target.value)} placeholder="Bulk action..." className="text-sm py-1.5" />
            <Button size="sm" loading={bulkLoading} onClick={applyBulkAction} disabled={!bulkAction}>Apply</Button>
          </div>
        )}
      </div>
      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <div className="px-4 py-2 border-b border-gray-100 flex items-center gap-2">
          <input type="checkbox" checked={selected.size === leads.length && leads.length > 0} onChange={toggleAll} className="w-4 h-4 rounded" />
          <span className="text-xs text-gray-400">Select all on page</span>
        </div>
        <Table columns={columns} data={leads} loading={loading} keyExtractor={(r) => r.id}
          onRowClick={(r) => navigate(`/leads/${r.id}`)} emptyMessage="No leads found" />
        <Pagination page={page} totalCount={total} limit={LIMIT} hasNext={hasNext} onPageChange={setPage} />
      </div>
      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="New Lead" size="lg">
        <LeadForm onSuccess={() => { setShowForm(false); fetchLeads(); }} onCancel={() => setShowForm(false)} />
      </Modal>
    </div>
  );
}
