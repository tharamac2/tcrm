import { useEffect, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import { PenTool, CheckCircle2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Spinner } from '@/components/ui/Spinner';
import axios from 'axios';
import toast from 'react-hot-toast';

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';
const publicApi = axios.create({ baseURL: `${BASE_URL}/api/v1` });

interface SignatureInfo {
  entity_type: string; entity_id: string; signer_name: string; status: string; token: string;
}

export default function SignaturePage() {
  const { token } = useParams<{ token: string }>();
  const [info, setInfo] = useState<SignatureInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [signed, setSigned] = useState(false);
  const [drawing, setDrawing] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const lastPos = useRef<{ x: number; y: number } | null>(null);

  useEffect(() => {
    publicApi.get<SignatureInfo>(`/esignatures/public/${token}`)
      .then(r => { setInfo(r.data); if (r.data.status === 'signed') setSigned(true); })
      .catch(() => setInfo(null))
      .finally(() => setLoading(false));
  }, [token]);

  function getPos(e: React.MouseEvent | React.TouchEvent, canvas: HTMLCanvasElement) {
    const rect = canvas.getBoundingClientRect();
    if ('touches' in e) {
      return { x: e.touches[0].clientX - rect.left, y: e.touches[0].clientY - rect.top };
    }
    return { x: (e as React.MouseEvent).clientX - rect.left, y: (e as React.MouseEvent).clientY - rect.top };
  }

  function startDraw(e: React.MouseEvent | React.TouchEvent) {
    const canvas = canvasRef.current; if (!canvas) return;
    setDrawing(true);
    lastPos.current = getPos(e, canvas);
  }

  function draw(e: React.MouseEvent | React.TouchEvent) {
    if (!drawing) return;
    const canvas = canvasRef.current; if (!canvas) return;
    const ctx = canvas.getContext('2d'); if (!ctx) return;
    const pos = getPos(e, canvas);
    ctx.strokeStyle = '#1e40af';
    ctx.lineWidth = 2.5;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.beginPath();
    if (lastPos.current) { ctx.moveTo(lastPos.current.x, lastPos.current.y); }
    ctx.lineTo(pos.x, pos.y);
    ctx.stroke();
    lastPos.current = pos;
  }

  function clearCanvas() {
    const canvas = canvasRef.current; if (!canvas) return;
    const ctx = canvas.getContext('2d'); if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
  }

  async function submitSignature() {
    const canvas = canvasRef.current; if (!canvas) return;
    const dataUrl = canvas.toDataURL('image/png');
    if (dataUrl === canvas.toDataURL()) { toast.error('Please draw your signature first'); return; }
    setSubmitting(true);
    try {
      await publicApi.post(`/esignatures/public/${token}/sign`, { signature_data: dataUrl });
      setSigned(true);
      toast.success('Document signed successfully!');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } }).response?.data?.detail?.message ?? 'Failed to sign';
      toast.error(msg);
    } finally { setSubmitting(false); }
  }

  if (loading) return <div className="min-h-screen flex items-center justify-center"><Spinner size="lg" /></div>;

  if (!info) return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center"><h1 className="text-2xl font-bold text-gray-800">Invalid Link</h1><p className="text-gray-500 mt-2">This signature link is invalid or has expired.</p></div>
    </div>
  );

  if (signed) return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-green-50 to-emerald-50">
      <div className="text-center bg-white rounded-2xl shadow-xl p-10 max-w-md mx-4">
        <CheckCircle2 className="w-16 h-16 text-green-500 mx-auto mb-4" />
        <h1 className="text-2xl font-bold text-gray-900 mb-2">Document Signed!</h1>
        <p className="text-gray-500">This document has been digitally signed and recorded securely.</p>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-50 py-10 px-4">
      <div className="max-w-lg mx-auto">
        <div className="bg-white rounded-2xl shadow-xl overflow-hidden">
          <div className="bg-primary-600 px-6 py-6 text-white">
            <PenTool className="w-8 h-8 mb-3 text-primary-200" />
            <h1 className="text-xl font-bold">E-Signature Required</h1>
            <p className="text-primary-200 text-sm mt-1 capitalize">
              {info.entity_type}: {info.entity_id.slice(0, 8)}...
            </p>
          </div>

          <div className="p-6 space-y-5">
            <div className="bg-blue-50 border border-blue-100 rounded-xl p-4 text-sm text-blue-800">
              <p><strong>{info.signer_name}</strong>, you have been requested to sign this document.</p>
              <p className="mt-1 text-blue-600 text-xs">By signing, you agree to the terms in the document.</p>
            </div>

            <div>
              <div className="flex items-center justify-between mb-2">
                <p className="text-sm font-semibold text-gray-700">Draw your signature below</p>
                <button onClick={clearCanvas} className="text-xs text-gray-400 hover:text-gray-600 underline">Clear</button>
              </div>
              <div className="border-2 border-dashed border-gray-300 rounded-xl bg-gray-50 p-1">
                <canvas
                  ref={canvasRef}
                  width={480} height={160}
                  className="w-full h-40 cursor-crosshair touch-none rounded-lg"
                  onMouseDown={startDraw}
                  onMouseMove={draw}
                  onMouseUp={() => setDrawing(false)}
                  onMouseLeave={() => setDrawing(false)}
                  onTouchStart={startDraw}
                  onTouchMove={draw}
                  onTouchEnd={() => setDrawing(false)}
                />
              </div>
              <p className="text-xs text-gray-400 mt-1">Use your mouse or touchscreen to sign</p>
            </div>

            <Button onClick={submitSignature} loading={submitting} className="w-full justify-center" size="lg">
              <CheckCircle2 className="w-4 h-4" /> Sign Document
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
