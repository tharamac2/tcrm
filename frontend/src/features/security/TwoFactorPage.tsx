import { useEffect, useState } from 'react';
import { Shield, ShieldCheck, QrCode, Key } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Spinner } from '@/components/ui/Spinner';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface TFAStatus { enabled: boolean; method: string | null; }
interface TOTPSetup { secret: string; otpauth_uri: string; }

export default function TwoFactorPage() {
  const [status, setStatus] = useState<TFAStatus | null>(null);
  const [setup, setSetup] = useState<TOTPSetup | null>(null);
  const [qrUrl, setQrUrl] = useState('');
  const [verifyCode, setVerifyCode] = useState('');
  const [loading, setLoading] = useState(true);
  const [verifying, setVerifying] = useState(false);

  async function fetchStatus() {
    const res = await api.get<TFAStatus>('/2fa/status').finally(() => setLoading(false));
    setStatus(res.data);
  }

  useEffect(() => { fetchStatus(); }, []);

  async function setupTOTP() {
    const res = await api.post<TOTPSetup>('/2fa/setup/totp');
    setSetup(res.data);
    const encodedUri = encodeURIComponent(res.data.otpauth_uri);
    setQrUrl(`https://api.qrserver.com/v1/create-qr-code/?size=200x200&data=${encodedUri}`);
  }

  async function verifyTOTP() {
    if (!verifyCode) { toast.error('Enter the code from your authenticator app'); return; }
    setVerifying(true);
    try {
      await api.post('/2fa/setup/totp/verify', { code: verifyCode });
      toast.success('2FA enabled successfully!');
      setSetup(null); setVerifyCode(''); fetchStatus();
    } catch { toast.error('Invalid code. Try again.'); }
    finally { setVerifying(false); }
  }

  async function disable2FA() {
    if (!confirm('Disable 2FA? Your account will be less secure.')) return;
    await api.post('/2fa/disable');
    toast.success('2FA disabled'); fetchStatus();
  }

  async function sendOTP() {
    await api.post('/2fa/send-otp');
    toast.success('OTP sent to your email');
  }

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;

  return (
    <div>
      <PageHeader title="Two-Factor Authentication" subtitle="Secure your account with 2FA" />
      <div className="max-w-lg space-y-6">
        <Card>
          <div className="flex items-center gap-3 mb-4">
            {status?.enabled
              ? <ShieldCheck className="w-8 h-8 text-green-500" />
              : <Shield className="w-8 h-8 text-gray-400" />}
            <div>
              <p className="font-semibold text-gray-900">{status?.enabled ? '2FA is Enabled' : '2FA is Disabled'}</p>
              <p className="text-sm text-gray-500">{status?.enabled ? `Method: ${status.method?.toUpperCase()}` : 'Your account is not protected by 2FA'}</p>
            </div>
          </div>

          {!status?.enabled && !setup && (
            <div className="space-y-3">
              <Button onClick={setupTOTP} className="w-full justify-center">
                <QrCode className="w-4 h-4" /> Set up Authenticator App (TOTP)
              </Button>
            </div>
          )}

          {setup && !status?.enabled && (
            <div className="space-y-4">
              <div className="bg-blue-50 rounded-lg p-4 text-sm text-blue-700">
                <p className="font-semibold mb-1">Step 1: Scan this QR code</p>
                <p>Use Google Authenticator, Authy, or any TOTP app to scan:</p>
              </div>
              {qrUrl && <img src={qrUrl} alt="QR Code" className="mx-auto rounded-lg border border-gray-200" />}
              <div className="bg-gray-50 p-3 rounded-lg">
                <p className="text-xs text-gray-500 mb-1">Manual entry secret:</p>
                <p className="font-mono text-sm break-all">{setup.secret}</p>
              </div>
              <div>
                <p className="text-sm font-medium text-gray-700 mb-2">Step 2: Enter the 6-digit code from your app</p>
                <div className="flex gap-2">
                  <Input value={verifyCode} onChange={(e) => setVerifyCode(e.target.value)} placeholder="000000" maxLength={6} className="text-center text-xl tracking-widest font-mono" />
                  <Button onClick={verifyTOTP} loading={verifying}>Verify</Button>
                </div>
              </div>
            </div>
          )}

          {status?.enabled && (
            <Button variant="danger" onClick={disable2FA} className="w-full justify-center mt-2">Disable 2FA</Button>
          )}
        </Card>

        <Card>
          <h3 className="font-semibold text-gray-800 mb-3 flex items-center gap-2"><Key className="w-4 h-4" /> Email OTP</h3>
          <p className="text-sm text-gray-500 mb-3">Alternatively, you can use email-based OTP for verification.</p>
          <Button variant="secondary" onClick={sendOTP}>Send OTP to Email</Button>
        </Card>
      </div>
    </div>
  );
}
