import { useEffect, useState } from 'react';
import { Bell, MessageCircle, Slack, Save } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Spinner } from '@/components/ui/Spinner';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Settings {
  telegram_chat_id: string | null; telegram_enabled: number;
  slack_webhook_url: string | null; slack_enabled: number;
  email_enabled: number; lead_assigned: number;
  task_due: number; payment_overdue: number; escalation_raised: number;
}

function Toggle({ label, desc, checked, onChange }: { label: string; desc: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <div className="flex items-center justify-between py-3 border-b border-gray-50 last:border-0">
      <div><p className="text-sm font-medium text-gray-800">{label}</p><p className="text-xs text-gray-400">{desc}</p></div>
      <button onClick={() => onChange(!checked)} className={`w-10 h-5 rounded-full transition-colors relative ${checked ? 'bg-primary-600' : 'bg-gray-200'}`}>
        <span className={`absolute top-0.5 w-4 h-4 rounded-full bg-white shadow transition-transform ${checked ? 'translate-x-5' : 'translate-x-0.5'}`} />
      </button>
    </div>
  );
}

export default function NotificationSettingsPage() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testingTg, setTestingTg] = useState(false);
  const [testingSl, setTestingSl] = useState(false);

  useEffect(() => {
    api.get<Settings>('/notification-settings').then(r => setSettings(r.data)).finally(() => setLoading(false));
  }, []);

  async function save() {
    if (!settings) return;
    setSaving(true);
    try { await api.put('/notification-settings', settings); toast.success('Settings saved'); }
    catch { toast.error('Failed'); }
    finally { setSaving(false); }
  }

  async function testTelegram() {
    setTestingTg(true);
    const res = await api.post<{ success: boolean; message?: string }>('/notification-settings/test-telegram').finally(() => setTestingTg(false));
    res.data.success ? toast.success('Telegram test sent!') : toast.error(res.data.message ?? 'Failed');
  }

  async function testSlack() {
    setTestingSl(true);
    const res = await api.post<{ success: boolean; message?: string }>('/notification-settings/test-slack').finally(() => setTestingSl(false));
    res.data.success ? toast.success('Slack test sent!') : toast.error(res.data.message ?? 'Failed');
  }

  if (loading || !settings) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;

  const set = (k: keyof Settings, v: unknown) => setSettings(prev => prev ? { ...prev, [k]: v } : prev);

  return (
    <div>
      <PageHeader title="Notification Settings" subtitle="Configure how you receive alerts"
        action={<Button onClick={save} loading={saving}><Save className="w-4 h-4" /> Save</Button>}
      />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 max-w-3xl">
        <Card>
          <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><MessageCircle className="w-5 h-5 text-[#229ED9]" /> Telegram</h3>
          <div className="space-y-3">
            <Input label="Chat ID" value={settings.telegram_chat_id ?? ''} onChange={(e) => set('telegram_chat_id', e.target.value)} placeholder="e.g. 123456789" />
            <Toggle label="Enable Telegram" desc="Receive notifications on Telegram" checked={!!settings.telegram_enabled} onChange={(v) => set('telegram_enabled', v ? 1 : 0)} />
            <p className="text-xs text-gray-400">Get your Chat ID from @userinfobot on Telegram. Set TELEGRAM_BOT_TOKEN in settings.</p>
            <Button size="sm" variant="secondary" loading={testingTg} onClick={testTelegram}>Test Connection</Button>
          </div>
        </Card>

        <Card>
          <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><Slack className="w-5 h-5 text-[#4A154B]" /> Slack</h3>
          <div className="space-y-3">
            <Input label="Webhook URL" value={settings.slack_webhook_url ?? ''} onChange={(e) => set('slack_webhook_url', e.target.value)} placeholder="https://hooks.slack.com/..." />
            <Toggle label="Enable Slack" desc="Post notifications to Slack channel" checked={!!settings.slack_enabled} onChange={(v) => set('slack_enabled', v ? 1 : 0)} />
            <p className="text-xs text-gray-400">Create an Incoming Webhook in your Slack workspace settings.</p>
            <Button size="sm" variant="secondary" loading={testingSl} onClick={testSlack}>Test Connection</Button>
          </div>
        </Card>

        <Card className="lg:col-span-2">
          <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><Bell className="w-5 h-5 text-primary-500" /> Notification Events</h3>
          <Toggle label="Lead Assigned" desc="When a lead is assigned to you" checked={!!settings.lead_assigned} onChange={(v) => set('lead_assigned', v ? 1 : 0)} />
          <Toggle label="Task Due" desc="When a task is due today" checked={!!settings.task_due} onChange={(v) => set('task_due', v ? 1 : 0)} />
          <Toggle label="Payment Overdue" desc="When a deal payment is overdue" checked={!!settings.payment_overdue} onChange={(v) => set('payment_overdue', v ? 1 : 0)} />
          <Toggle label="Escalation Raised" desc="When an escalation is raised for you" checked={!!settings.escalation_raised} onChange={(v) => set('escalation_raised', v ? 1 : 0)} />
          <Toggle label="Email Notifications" desc="Receive notifications by email" checked={!!settings.email_enabled} onChange={(v) => set('email_enabled', v ? 1 : 0)} />
        </Card>
      </div>
    </div>
  );
}
