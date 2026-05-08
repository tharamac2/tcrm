import { useEffect, useState, useRef } from 'react';
import { Camera, Key, Save } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Spinner } from '@/components/ui/Spinner';
import { useAuth } from '@/hooks/useAuth';


import api from '@/utils/api';
import toast from 'react-hot-toast';

interface ProfileData { id: string; email: string; full_name: string; phone: string | null; department: string | null; employee_id: string | null; avatar_url: string | null; role: { id: string; name: string } | null; hierarchy_level: number; status: string; created_at: string; }

export default function ProfilePage() {
  const { fetchMe } = useAuth();

  const fileInputRef = useRef<HTMLInputElement>(null);
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);
  const [currentPwd, setCurrentPwd] = useState('');
  const [newPwd, setNewPwd] = useState('');

  useEffect(() => {
    api.get<ProfileData>('/profile').then((r) => setProfile(r.data)).finally(() => setLoading(false));
  }, []);

  async function handleAvatarUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]; if (!file) return;
    setUploadingAvatar(true);
    try {
      const form = new FormData(); form.append('file', file);
      const res = await api.post<{ avatar_url: string }>('/profile/avatar', form, { headers: { 'Content-Type': 'multipart/form-data' } });
      setProfile((p) => p ? { ...p, avatar_url: res.data.avatar_url } : p);
      toast.success('Avatar updated');
      await fetchMe();
    } catch { toast.error('Upload failed'); }
    finally { setUploadingAvatar(false); e.target.value = ''; }
  }

  async function handlePasswordChange() {
    if (!currentPwd || !newPwd) { toast.error('Fill in both fields'); return; }
    setSavingPassword(true);
    try {
      await api.post('/profile/change-password', { current_password: currentPwd, new_password: newPwd });
      toast.success('Password changed'); setCurrentPwd(''); setNewPwd('');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } }).response?.data?.detail?.message ?? 'Failed';
      toast.error(msg);
    } finally { setSavingPassword(false); }
  }

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;
  if (!profile) return null;

  const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

  return (
    <div>
      <PageHeader title="My Profile" subtitle="Manage your personal information" />
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="flex flex-col items-center py-8">
          <div className="relative mb-4">
            {profile.avatar_url ? (
              <img src={`${BASE_URL}${profile.avatar_url}`} alt="" className="w-24 h-24 rounded-full object-cover ring-4 ring-primary-100" />
            ) : (
              <div className="w-24 h-24 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-bold text-3xl ring-4 ring-primary-50">
                {profile.full_name.charAt(0)}
              </div>
            )}
            <button onClick={() => fileInputRef.current?.click()}
              className="absolute bottom-0 right-0 w-8 h-8 bg-primary-600 rounded-full flex items-center justify-center text-white shadow-md hover:bg-primary-700 transition-colors"
              disabled={uploadingAvatar}>
              {uploadingAvatar ? <Spinner size="sm" className="border-white border-t-transparent" /> : <Camera className="w-4 h-4" />}
            </button>
            <input ref={fileInputRef} type="file" accept="image/*" className="hidden" onChange={handleAvatarUpload} />
          </div>
          <h2 className="text-lg font-bold text-gray-900">{profile.full_name}</h2>
          <p className="text-sm text-gray-500">{profile.role?.name ?? '—'}</p>
          <p className="text-xs text-gray-400 mt-1">Level {profile.hierarchy_level}</p>
          <div className="mt-4 w-full space-y-2 text-sm">
            <div className="flex justify-between"><span className="text-gray-500">Email</span><span className="font-medium">{profile.email}</span></div>
            <div className="flex justify-between"><span className="text-gray-500">Department</span><span className="font-medium">{profile.department ?? '—'}</span></div>
            <div className="flex justify-between"><span className="text-gray-500">Employee ID</span><span className="font-medium">{profile.employee_id ?? '—'}</span></div>
            <div className="flex justify-between"><span className="text-gray-500">Status</span><span className={`font-medium ${profile.status === 'active' ? 'text-green-600' : 'text-red-600'}`}>{profile.status}</span></div>
          </div>
        </Card>

        <div className="lg:col-span-2 space-y-6">
          <Card>
            <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><Key className="w-4 h-4" /> Change Password</h3>
            <div className="space-y-3">
              <Input label="Current Password" type="password" value={currentPwd} onChange={(e) => setCurrentPwd(e.target.value)} />
              <Input label="New Password" type="password" value={newPwd} onChange={(e) => setNewPwd(e.target.value)} hint="Minimum 8 characters" />
              <div className="flex justify-end">
                <Button onClick={handlePasswordChange} loading={savingPassword}><Save className="w-4 h-4" /> Update Password</Button>
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
