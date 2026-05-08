import { useState } from 'react';
import { MessageCircle, Send } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Template { name: string; text: string; }

export default function WhatsAppPage() {
  const [leadId, setLeadId] = useState('');
  const [toNumber, setToNumber] = useState('');
  const [message, setMessage] = useState('');
  const [sending, setSending] = useState(false);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [loadingTemplates, setLoadingTemplates] = useState(false);

  async function fetchTemplates() {
    setLoadingTemplates(true);
    const res = await api.get<{ templates: Template[] }>('/whatsapp/templates').finally(() => setLoadingTemplates(false));
    setTemplates(res.data.templates);
  }

  useState(() => { fetchTemplates(); });

  async function sendMessage() {
    if (!message.trim() || !toNumber.trim()) { toast.error('Phone number and message are required'); return; }
    setSending(true);
    try {
      const res = await api.post<{ message: string; to: string }>('/whatsapp/send', { to_number: toNumber, message, ...(leadId && { lead_id: leadId }) });
      toast.success(`Sent to ${res.data.to}`);
      setMessage('');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } }).response?.data?.detail?.message ?? 'Failed to send';
      toast.error(msg);
    } finally { setSending(false); }
  }

  return (
    <div>
      <PageHeader title="WhatsApp Messenger" subtitle="Send WhatsApp messages to leads" />
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <Card>
            <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><MessageCircle className="w-5 h-5 text-green-500" /> Compose Message</h3>
            <div className="space-y-3">
              <Input label="Lead ID (optional)" placeholder="Paste lead UUID to auto-fill number" value={leadId} onChange={(e) => setLeadId(e.target.value)} />
              <Input label="WhatsApp Number *" placeholder="+91 98765 43210" value={toNumber} onChange={(e) => setToNumber(e.target.value)} />
              <div>
                <label className="text-sm font-medium text-gray-700">Message *</label>
                <textarea
                  className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 resize-none"
                  rows={6} value={message} onChange={(e) => setMessage(e.target.value)}
                  placeholder="Type your WhatsApp message here..."
                />
                <p className="text-xs text-gray-400 mt-1">{message.length}/1024 characters</p>
              </div>
              <div className="flex justify-between items-center">
                <p className="text-xs text-gray-400">Messages are sent via WhatsApp Business API</p>
                <Button onClick={sendMessage} loading={sending} disabled={!message.trim() || !toNumber.trim()}>
                  <Send className="w-4 h-4" /> Send Message
                </Button>
              </div>
            </div>
          </Card>
        </div>

        <div>
          <Card>
            <h3 className="font-semibold text-gray-800 mb-4">Quick Templates</h3>
            {loadingTemplates ? <p className="text-sm text-gray-400">Loading...</p> : (
              <div className="space-y-2">
                {templates.map((t) => (
                  <button key={t.name} onClick={() => setMessage(t.text)}
                    className="w-full text-left p-3 rounded-lg border border-gray-100 hover:border-primary-200 hover:bg-primary-50/50 transition-colors">
                    <p className="text-xs font-semibold text-primary-600 capitalize mb-1">{t.name.replace('_', ' ')}</p>
                    <p className="text-xs text-gray-500 line-clamp-2">{t.text}</p>
                  </button>
                ))}
              </div>
            )}
          </Card>
          <Card className="mt-4">
            <h4 className="font-semibold text-sm text-gray-700 mb-2">Setup</h4>
            <p className="text-xs text-gray-500">Configure your Twilio credentials in Settings to enable WhatsApp messaging. You can use the Twilio sandbox for testing.</p>
            <div className="mt-3 space-y-1 text-xs text-gray-500">
              <p>• TWILIO_ACCOUNT_SID</p>
              <p>• TWILIO_AUTH_TOKEN</p>
              <p>• TWILIO_WHATSAPP_FROM</p>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
