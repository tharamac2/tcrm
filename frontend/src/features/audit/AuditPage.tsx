import { useEffect, useState } from 'react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Table } from '@/components/ui/Table';
import { Pagination } from '@/components/shared/Pagination';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import api from '@/utils/api';
import { formatDateTime } from '@/utils/helpers';
import toast from 'react-hot-toast';

interface AuditEntry { id: string; user_id: string; user_name: string; action: string; entity_type: string; entity_id: string; metadata: Record<string, unknown>; created_at: string; }

export default function AuditPage() {
  const [logs, setLogs] = useState<AuditEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [entityType, setEntityType] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const LIMIT = 50;

  async function fetch() {
    setLoading(true);
    try {
      const params = new URLSearchParams({ page: String(page), limit: String(LIMIT) });
      if (entityType) params.set('entity_type', entityType);
      if (startDate) params.set('start_date', startDate);
      if (endDate) params.set('end_date', endDate);
      const res = await api.get<{ items: AuditEntry[]; total_count: number; has_next: boolean }>(`/audit?${params}`);
      setLogs(res.data.items); setTotal(res.data.total_count); setHasNext(res.data.has_next);
    } catch { toast.error('Failed to load audit log'); }
    finally { setLoading(false); }
  }

  useEffect(() => { fetch(); }, [page, entityType, startDate, endDate]);

  const columns = [
    { key: 'created_at', header: 'Time', render: (r: AuditEntry) => <span className="text-xs">{formatDateTime(r.created_at)}</span> },
    { key: 'user_name', header: 'User', render: (r: AuditEntry) => <span className="font-medium">{r.user_name}</span> },
    { key: 'action', header: 'Action', render: (r: AuditEntry) => <code className="text-xs bg-gray-100 px-1.5 py-0.5 rounded">{r.action}</code> },
    { key: 'entity_type', header: 'Entity', render: (r: AuditEntry) => <span className="capitalize text-sm">{r.entity_type}</span> },
    { key: 'entity_id', header: 'ID', render: (r: AuditEntry) => <span className="text-xs text-gray-400 font-mono">{r.entity_id.slice(0, 8)}…</span> },
  ];

  const ENTITY_OPTIONS = [
    { value: 'lead', label: 'Lead' }, { value: 'deal', label: 'Deal' }, { value: 'task', label: 'Task' },
    { value: 'user', label: 'User' }, { value: 'call_log', label: 'Call Log' }, { value: 'quotation', label: 'Quotation' },
  ];

  return (
    <div>
      <PageHeader title="Audit Log" subtitle={`${total} total entries`} />
      <div className="flex flex-wrap gap-3 mb-4">
        <Select options={ENTITY_OPTIONS} value={entityType} onChange={(e) => { setEntityType(e.target.value); setPage(1); }} placeholder="All entities" className="text-sm py-1.5" />
        <Input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="text-sm py-1.5 w-40" />
        <Input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} className="text-sm py-1.5 w-40" />
        <button onClick={() => { setEntityType(''); setStartDate(''); setEndDate(''); setPage(1); }} className="text-sm text-gray-500 hover:text-gray-700">Reset</button>
      </div>
      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={logs} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No audit entries found" />
        <Pagination page={page} totalCount={total} limit={LIMIT} hasNext={hasNext} onPageChange={setPage} />
      </div>
    </div>
  );
}
