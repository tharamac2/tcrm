import { useState } from 'react';
import { QrCode, Download, Link } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useAuth } from '@/hooks/useAuth';
import api from '@/utils/api';
import toast from 'react-hot-toast';

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

export default function QRPage() {
  const { user } = useAuth();
  const [customUrl, setCustomUrl] = useState('');
  const [urlQr, setUrlQr] = useState('');
  const [generatingUrl, setGeneratingUrl] = useState(false);

  async function generateUrlQR() {
    if (!customUrl.trim()) { toast.error('Enter a URL'); return; }
    setGeneratingUrl(true);
    try {
      const res = await api.get<{ qr_base64: string }>(`/qr/url?url=${encodeURIComponent(customUrl)}`);
      setUrlQr(res.data.qr_base64);
    } catch { toast.error('Failed to generate QR'); }
    finally { setGeneratingUrl(false); }
  }

  function downloadContactQR() {
    const token = localStorage.getItem('access_token');
    const link = document.createElement('a');
    link.href = `${BASE_URL}/api/v1/qr/contact.png`;
    fetch(link.href, { headers: { Authorization: `Bearer ${token ?? ''}` } })
      .then(r => r.blob()).then(blob => { link.href = URL.createObjectURL(blob); link.download = 'my-contact-qr.png'; link.click(); });
  }

  function downloadUrlQR() {
    const a = document.createElement('a'); a.href = `data:image/png;base64,${urlQr}`; a.download = 'qr-code.png'; a.click();
  }

  return (
    <div>
      <PageHeader title="QR Code Generator" subtitle="Generate QR codes for contacts and URLs" />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 max-w-3xl">
        <Card>
          <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><QrCode className="w-5 h-5 text-primary-500" /> My Contact Card</h3>
          <p className="text-sm text-gray-500 mb-4">Generate a vCard QR code with your contact information. Anyone can scan it to save your details.</p>
          <div className="bg-gray-50 rounded-lg p-3 mb-4 text-sm space-y-1">
            <p><span className="text-gray-400">Name:</span> {user?.full_name}</p>
            <p><span className="text-gray-400">Email:</span> {user?.email}</p>
            <p><span className="text-gray-400">Company:</span> Tharamac</p>
          </div>
          <Button onClick={downloadContactQR} className="w-full justify-center"><Download className="w-4 h-4" /> Download Contact QR</Button>
        </Card>

        <Card>
          <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><Link className="w-5 h-5 text-primary-500" /> URL QR Code</h3>
          <p className="text-sm text-gray-500 mb-4">Convert any URL into a scannable QR code.</p>
          <div className="space-y-3">
            <Input label="URL" value={customUrl} onChange={(e) => setCustomUrl(e.target.value)} placeholder="https://example.com" />
            <Button onClick={generateUrlQR} loading={generatingUrl} className="w-full justify-center">Generate QR Code</Button>
          </div>
          {urlQr && (
            <div className="mt-4 text-center">
              <img src={`data:image/png;base64,${urlQr}`} alt="QR Code" className="mx-auto rounded-lg border border-gray-200 mb-3" style={{ width: 180 }} />
              <Button size="sm" variant="secondary" onClick={downloadUrlQR}><Download className="w-3.5 h-3.5" /> Download PNG</Button>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
