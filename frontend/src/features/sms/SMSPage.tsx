import { useState } from 'react';
import { MessageSquare, Send } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import api from '@/utils/api';
import toast from 'react-hot-toast';

const SMS_TEMPLATES = [
  { label: 'Follow Up', text: 'Hi, this is a follow-up from {company}. Please call us at your convenience.' },
  { label: 'Appointment', text: 'Reminder: Your appointment is scheduled for {date} at {time}. - {company}' },
  { label: 'Payment Due', text: 'Your payment of {amount} is due on {date}. Please contact us at {phone}.' },
  { label: 'Welcome', text: 'Welcome to {company}! We are excited to serve you. Contact us anytime.' },
];

export default function SMSPage() {
  const [leadId, setLeadId] = useState('');
  const [toNumber, setToNumber] = useState('');
  const [message, setMessage] = useState('');
  const [sending, setSending] = useState(false);

  async function sendSMS() {
    if (!message.trim() || !toNumber.trim()) { toast.error('Phone number and message required'); return; }
    setSending(true);
    try {
      const res = await api.post<{ to: string; status: string }>('/sms/send', { to_number: toNumber, message, ...(leadId && { lead_id: leadId }) });
      toast.success(`SMS sent to ${res.data.to}`);
      setMessage('');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } }).response?.data?.detail?.message ?? 'Failed';
      toast.error(msg);
    } finally { setSending(false); }
  }

  return (
    <div>
      <PageHeader title="SMS Gateway" subtitle="Send SMS to leads via Twilio" />
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <Card>
            <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><MessageSquare className="w-5 h-5 text-blue-500" /> Compose SMS</h3>
            <div className="space-y-3">
              <Input label="Lead ID (optional)" placeholder="Paste lead UUID" value={leadId} onChange={(e) => setLeadId(e.target.value)} />
              <Input label="Phone Number *" placeholder="+91 98765 43210" value={toNumber} onChange={(e) => setToNumber(e.target.value)} />
              <div>
                <label className="text-sm font-medium text-gray-700">Message * <span className="text-gray-400 font-normal">({message.length}/160)</span></label>
                <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 resize-none" rows={5} value={message} onChange={(e) => setMessage(e.target.value.slice(0, 160))} placeholder="Type your SMS..." />
              </div>
              <div className="flex justify-end">
                <Button onClick={sendSMS} loading={sending} disabled={!message.trim() || !toNumber.trim()}>
                  <Send className="w-4 h-4" /> Send SMS
                </Button>
              </div>
            </div>
          </Card>
        </div>
        <div>
          <Card>
            <h3 className="font-semibold text-gray-800 mb-3">SMS Templates</h3>
            <div className="space-y-2">
              {SMS_TEMPLATES.map((t) => (
                <button key={t.label} onClick={() => setMessage(t.text)} className="w-full text-left p-3 rounded-lg border border-gray-100 hover:border-primary-200 hover:bg-primary-50/50 transition-colors">
                  <p className="text-xs font-semibold text-primary-600 mb-1">{t.label}</p>
                  <p className="text-xs text-gray-500 line-clamp-2">{t.text}</p>
                </button>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
