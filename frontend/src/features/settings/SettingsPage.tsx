import { useEffect, useState } from 'react';
import { Save } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Spinner } from '@/components/ui/Spinner';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Setting { key: string; value: string; label: string; group: string; }

export default function SettingsPage() {
  const [settings, setSettings] = useState<Setting[]>([]);
  const [loading, setLoading] = useState(true);
  const [values, setValues] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.get<{ settings: Setting[] }>('/settings').then((r) => {
      setSettings(r.data.settings);
      const map: Record<string, string> = {};
      r.data.settings.forEach((s) => { map[s.key] = s.value; });
      setValues(map);
    }).finally(() => setLoading(false));
  }, []);

  async function save() {
    setSaving(true);
    try {
      await api.put('/settings', { settings: values });
      toast.success('Settings saved');
    } catch { toast.error('Failed to save'); }
    finally { setSaving(false); }
  }

  const groups = [...new Set(settings.map((s) => s.group))];

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;

  return (
    <div>
      <PageHeader title="System Settings" subtitle="Configure company-wide preferences"
        action={<Button onClick={save} loading={saving}><Save className="w-4 h-4" /> Save All</Button>}
      />
      <div className="space-y-6">
        {groups.map((group) => (
          <Card key={group}>
            <h3 className="font-semibold text-gray-800 mb-4 capitalize">{group} Settings</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {settings.filter((s) => s.group === group).map((s) => (
                <Input key={s.key} label={s.label} value={values[s.key] ?? ''}
                  onChange={(e) => setValues((prev) => ({ ...prev, [s.key]: e.target.value }))} />
              ))}
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
