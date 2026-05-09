import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Phone, Mail, Building2, MapPin, Calendar, Send } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Spinner } from '@/components/ui/Spinner';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { DocumentManager } from '@/components/shared/DocumentManager';
import { formatDate, formatDateTime, timeAgo } from '@/utils/helpers';
import api from '@/utils/api';
import type { Lead, CallLog } from '@/types';
import toast from 'react-hot-toast';

export default function LeadDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [lead, setLead] = useState<Lead | null>(null);
  const [callLogs, setCallLogs] = useState<CallLog[]>([]);
  const [timeline, setTimeline] = useState<Array<{ id: string; action: string; created_at: string; metadata: Record<string, unknown> }>>([]);
  const [activeTab, setActiveTab] = useState<'call-logs' | 'tasks' | 'timeline' | 'notes' | 'documents' | 'email'>('call-logs');
  const [loading, setLoading] = useState(true);
  const [notes, setNotes] = useState('');
  const [savingNotes, setSavingNotes] = useState(false);
  const [showEmailModal, setShowEmailModal] = useState(false);
  const [emailSubject, setEmailSubject] = useState('');
  const [emailBody, setEmailBody] = useState('');
  const [sendingEmail, setSendingEmail] = useState(false);

  async function fetchLead() {
    if (!id) return;
    try {
      const [leadRes, logsRes, timelineRes] = await Promise.all([
        api.get<Lead>(`/leads/${id}`),
        api.get<{ items: CallLog[] }>(`/leads/${id}/call-logs`),
        api.get<{ items: typeof timeline }>(`/leads/${id}/timeline`),
      ]);
      setLead(leadRes.data);
      setNotes(leadRes.data.notes ?? '');
      setCallLogs(logsRes.data.items);
      setTimeline(timelineRes.data.items);
    } catch {
      toast.error('Failed to load lead');
      navigate('/leads');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { fetchLead(); }, [id]);

  async function saveNotes() {
    if (!id) return;
    setSavingNotes(true);
    try {
      await api.put(`/leads/${id}`, { notes });
      toast.success('Notes saved');
    } catch {
      toast.error('Failed to save notes');
    } finally {
      setSavingNotes(false);
    }
  }

  async function sendEmail() {
    if (!id || !emailSubject || !emailBody) { toast.error('Subject and body required'); return; }
    setSendingEmail(true);
    try {
      await api.post('/email/send', { lead_id: id, subject: emailSubject, body: emailBody });
      toast.success('Email sent!');
      setShowEmailModal(false);
      setEmailSubject(''); setEmailBody('');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } }).response?.data?.detail?.message ?? 'Failed to send';
      toast.error(msg);
    } finally { setSendingEmail(false); }
  }

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;
  if (!lead) return null;

  const tabs = [
    { id: 'call-logs' as const, label: `Call Logs (${callLogs.length})` },
    { id: 'tasks' as const, label: 'Tasks' },
    { id: 'timeline' as const, label: `Timeline (${timeline.length})` },
    { id: 'notes' as const, label: 'Notes' },
    { id: 'documents' as const, label: 'Documents' },
    { id: 'email' as const, label: 'Send Email' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="sm" onClick={() => navigate('/leads')}>
          <ArrowLeft className="w-4 h-4" /> Back
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{lead.contact_name}</h1>
          <p className="text-sm text-gray-500">{lead.company_name ?? 'No company'}</p>
        </div>
        <div className="ml-auto flex gap-2">
          <Badge status={lead.status} />
          <Badge status={lead.priority} />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-1">
          <h3 className="font-semibold text-gray-800 mb-4">Contact Info</h3>
          <div className="space-y-3 text-sm">
            {lead.phone && (
              <div className="flex items-center gap-2 text-gray-600">
                <Phone className="w-4 h-4 text-gray-400" />
                {lead.phone}
              </div>
            )}
            {lead.email && (
              <div className="flex items-center gap-2 text-gray-600">
                <Mail className="w-4 h-4 text-gray-400" />
                {lead.email}
              </div>
            )}
            {lead.company_name && (
              <div className="flex items-center gap-2 text-gray-600">
                <Building2 className="w-4 h-4 text-gray-400" />
                {lead.company_name}
              </div>
            )}
            {lead.address && (
              <div className="flex items-start gap-2 text-gray-600">
                <MapPin className="w-4 h-4 text-gray-400 mt-0.5" />
                {lead.address}
              </div>
            )}
            {lead.next_follow_up && (
              <div className="flex items-center gap-2 text-gray-600">
                <Calendar className="w-4 h-4 text-gray-400" />
                Follow-up: {formatDate(lead.next_follow_up)}
              </div>
            )}
          </div>
          <div className="mt-4 pt-4 border-t border-gray-100 space-y-2 text-xs text-gray-500">
            <p>Source: <span className="capitalize font-medium">{lead.source.replace('_', ' ')}</span></p>
            {lead.campaign_name && <p>Campaign: <span className="font-medium">{lead.campaign_name}</span></p>}
            {lead.assignee_name && <p>Assigned to: <span className="font-medium">{lead.assignee_name}</span></p>}
            <p>Created: {formatDate(lead.created_at)}</p>
          </div>
        </Card>

        <Card className="lg:col-span-2" padding={false}>
          <div className="flex border-b border-gray-200">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === tab.id
                    ? 'border-primary-600 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="p-6">
            {activeTab === 'call-logs' && (
              <div className="space-y-3">
                {callLogs.length === 0 ? (
                  <p className="text-sm text-gray-400 text-center py-8">No call logs yet</p>
                ) : (
                  callLogs.map((log) => (
                    <div key={log.id} className="flex items-start gap-3 p-3 bg-gray-50 rounded-lg">
                      <div className="flex-1">
                        <div className="flex items-center gap-2">
                          <Badge status={log.outcome} />
                          <span className="text-xs text-gray-500">{formatDateTime(log.called_at)}</span>
                          <span className="text-xs text-gray-400">{log.duration_minutes}m</span>
                        </div>
                        {log.notes && <p className="text-sm text-gray-600 mt-1">{log.notes}</p>}
                      </div>
                    </div>
                  ))
                )}
              </div>
            )}

            {activeTab === 'timeline' && (
              <div className="space-y-3">
                {timeline.length === 0 ? (
                  <p className="text-sm text-gray-400 text-center py-8">No activity yet</p>
                ) : (
                  timeline.map((item) => (
                    <div key={item.id} className="flex items-start gap-3">
                      <div className="w-2 h-2 rounded-full bg-primary-400 mt-1.5 flex-shrink-0" />
                      <div>
                        <p className="text-sm text-gray-700 capitalize">{item.action.replace('.', ': ').replace(/_/g, ' ')}</p>
                        <p className="text-xs text-gray-400">{timeAgo(item.created_at)}</p>
                      </div>
                    </div>
                  ))
                )}
              </div>
            )}

            {activeTab === 'tasks' && (
              <p className="text-sm text-gray-400 text-center py-8">Tasks are managed on the Tasks page</p>
            )}

            {activeTab === 'notes' && (
              <div className="space-y-3">
                <textarea
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  className="w-full h-48 rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 resize-none"
                  placeholder="Add notes about this lead..."
                />
                <Button onClick={saveNotes} loading={savingNotes} size="sm">Save Notes</Button>
              </div>
            )}

            {activeTab === 'documents' && id && (
              <DocumentManager entityType="lead" entityId={id} />
            )}

            {activeTab === 'email' && (
              <div className="space-y-3">
                {lead.email ? (
                  <>
                    <p className="text-sm text-gray-500">Send an email to <strong>{lead.email}</strong></p>
                    <input
                      type="text" value={emailSubject} onChange={e => setEmailSubject(e.target.value)}
                      placeholder="Subject line"
                      className="block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                    />
                    <textarea
                      value={emailBody} onChange={e => setEmailBody(e.target.value)}
                      rows={6} placeholder="Write your email message..."
                      className="block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 resize-none"
                    />
                    <div className="flex justify-between items-center">
                      <p className="text-xs text-gray-400">Email tracking pixel will be added automatically</p>
                      <Button onClick={sendEmail} loading={sendingEmail} size="sm">
                        <Send className="w-4 h-4" /> Send Email
                      </Button>
                    </div>
                  </>
                ) : (
                  <p className="text-sm text-gray-400 text-center py-8">This lead has no email address</p>
                )}
              </div>
            )}
          </div>
        </Card>
      </div>

      <Modal isOpen={showEmailModal} onClose={() => setShowEmailModal(false)} title="Send Email">
        <div className="space-y-3">
          <Input label="Subject" value={emailSubject} onChange={e => setEmailSubject(e.target.value)} />
          <div>
            <label className="text-sm font-medium text-gray-700">Body</label>
            <textarea value={emailBody} onChange={e => setEmailBody(e.target.value)} rows={6} className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" />
          </div>
          <div className="flex justify-end gap-3">
            <Button variant="secondary" onClick={() => setShowEmailModal(false)}>Cancel</Button>
            <Button loading={sendingEmail} onClick={sendEmail}>Send</Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
