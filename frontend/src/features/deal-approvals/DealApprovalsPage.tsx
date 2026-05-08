import { useEffect, useState } from 'react';
import { CheckCircle2, XCircle } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Spinner } from '@/components/ui/Spinner';
import { formatCurrency, timeAgo } from '@/utils/helpers';
import { useAuth } from '@/hooks/useAuth';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Approval { id: string; deal_id: string; deal_title: string; deal_value: number; status: string; reason: string | null; approver_note: string | null; created_at: string; decided_at: string | null; }

export default function DealApprovalsPage() {
  const { user } = useAuth();
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [loading, setLoading] = useState(true);
  const canDecide = (user?.hierarchy_level ?? 0) >= 2;

  async function fetchApprovals() {
    const res = await api.get<{ items: Approval[] }>('/deal-approvals').finally(() => setLoading(false));
    setApprovals(res.data.items);
  }

  useEffect(() => { fetchApprovals(); }, []);

  async function decide(id: string, status: 'approved' | 'rejected') {
    const note = status === 'rejected' ? prompt('Rejection reason (optional):') : null;
    await api.post(`/deal-approvals/${id}/decide`, { status, note });
    toast.success(`Deal ${status}`); fetchApprovals();
  }

  const pending = approvals.filter(a => a.status === 'pending');
  const decided = approvals.filter(a => a.status !== 'pending');

  return (
    <div>
      <PageHeader title="Deal Approvals" subtitle={`${pending.length} pending`} />
      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="space-y-6">
          {pending.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">Awaiting Decision</h3>
              <div className="space-y-3">
                {pending.map(a => (
                  <Card key={a.id} className="border-yellow-200 bg-yellow-50/30">
                    <div className="flex items-start justify-between">
                      <div>
                        <p className="font-semibold text-gray-900">{a.deal_title}</p>
                        <p className="text-sm text-gray-500">Value: <span className="font-semibold text-primary-600">{formatCurrency(a.deal_value)}</span></p>
                        {a.reason && <p className="text-sm text-gray-600 mt-1">Reason: {a.reason}</p>}
                        <p className="text-xs text-gray-400 mt-1">{timeAgo(a.created_at)}</p>
                      </div>
                      {canDecide && (
                        <div className="flex gap-2 ml-4">
                          <Button size="sm" onClick={() => decide(a.id, 'approved')} className="bg-green-600 hover:bg-green-700">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                          </Button>
                          <Button size="sm" variant="danger" onClick={() => decide(a.id, 'rejected')}>
                            <XCircle className="w-3.5 h-3.5" /> Reject
                          </Button>
                        </div>
                      )}
                    </div>
                  </Card>
                ))}
              </div>
            </div>
          )}
          {decided.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">History</h3>
              <div className="space-y-2">
                {decided.map(a => (
                  <div key={a.id} className="flex items-center justify-between px-4 py-3 bg-white rounded-xl border border-gray-100">
                    <div>
                      <p className="font-medium text-gray-900 text-sm">{a.deal_title}</p>
                      <p className="text-xs text-gray-400">{formatCurrency(a.deal_value)} · {timeAgo(a.created_at)}</p>
                    </div>
                    <Badge status={a.status} />
                  </div>
                ))}
              </div>
            </div>
          )}
          {approvals.length === 0 && <p className="text-center text-gray-400 py-16">No deal approvals yet</p>}
        </div>
      )}
    </div>
  );
}
