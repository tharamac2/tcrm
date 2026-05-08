"""Writes all v4 frontend pages for Tharamac CRM."""
import os

BASE = "C:/Users/ADMIN/Desktop/TCRM/frontend/src"


def w(path, content):
    full = os.path.join(BASE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"  wrote {path}")


# ── AI CHATBOT WIDGET ─────────────────────────────────────────────────────────
w("components/shared/ChatbotWidget.tsx", """
import { useState, useRef, useEffect } from 'react';
import { MessageCircle, X, Send, Bot } from 'lucide-react';
import api from '@/utils/api';

interface Message { role: 'user' | 'bot'; text: string; }

const SUGGESTIONS = [
  'How many leads do we have?',
  "What's our total revenue?",
  'Who is the top performer?',
  'How many overdue tasks?',
];

export function ChatbotWidget() {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([{ role: 'bot', text: 'Hi! I\\'m your CRM assistant. Ask me anything about your leads, deals, calls, or performance.' }]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  async function sendMessage(text?: string) {
    const msg = text || input.trim();
    if (!msg || loading) return;
    setInput('');
    setMessages(prev => [...prev, { role: 'user', text: msg }]);
    setLoading(true);
    try {
      const res = await api.post<{ reply: string }>('/chatbot/ask', { message: msg });
      setMessages(prev => [...prev, { role: 'bot', text: res.data.reply }]);
    } catch {
      setMessages(prev => [...prev, { role: 'bot', text: 'Sorry, I encountered an error. Please try again.' }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed bottom-24 right-6 z-50">
      {open && (
        <div className="mb-3 w-80 bg-white rounded-2xl shadow-2xl border border-gray-200 flex flex-col overflow-hidden" style={{ height: '480px' }}>
          {/* Header */}
          <div className="bg-primary-600 px-4 py-3 flex items-center justify-between flex-shrink-0">
            <div className="flex items-center gap-2">
              <Bot className="w-5 h-5 text-white" />
              <div>
                <p className="text-white font-semibold text-sm">CRM Assistant</p>
                <p className="text-primary-200 text-xs">Ask me anything</p>
              </div>
            </div>
            <button onClick={() => setOpen(false)} className="text-primary-200 hover:text-white">
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-3 space-y-3">
            {messages.map((m, i) => (
              <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[85%] px-3 py-2 rounded-2xl text-sm whitespace-pre-wrap ${
                  m.role === 'user' ? 'bg-primary-600 text-white rounded-br-sm' : 'bg-gray-100 text-gray-800 rounded-bl-sm'
                }`}
                  dangerouslySetInnerHTML={{ __html: m.text.replace(/\\*\\*(.+?)\\*\\*/g, '<strong>$1</strong>').replace(/\\n/g, '<br/>') }}
                />
              </div>
            ))}
            {loading && (
              <div className="flex justify-start">
                <div className="bg-gray-100 px-3 py-2 rounded-2xl rounded-bl-sm">
                  <div className="flex gap-1"><span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" /><span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }} /><span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }} /></div>
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Suggestions */}
          {messages.length <= 2 && (
            <div className="px-3 pb-2 flex flex-wrap gap-1">
              {SUGGESTIONS.map((s) => (
                <button key={s} onClick={() => sendMessage(s)} className="text-xs bg-primary-50 text-primary-700 px-2 py-1 rounded-full hover:bg-primary-100 transition-colors">{s}</button>
              ))}
            </div>
          )}

          {/* Input */}
          <div className="px-3 py-2 border-t border-gray-100 flex gap-2 flex-shrink-0">
            <input
              type="text" value={input} onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
              placeholder="Ask a question..." disabled={loading}
              className="flex-1 text-sm border border-gray-200 rounded-lg px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-primary-500 disabled:opacity-50"
            />
            <button onClick={() => sendMessage()} disabled={!input.trim() || loading} className="p-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 transition-colors">
              <Send className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      )}

      <button onClick={() => setOpen(v => !v)} className={`w-14 h-14 rounded-full shadow-xl flex items-center justify-center transition-all ${open ? 'bg-gray-700' : 'bg-primary-600 hover:bg-primary-700'} text-white`}>
        {open ? <X className="w-6 h-6" /> : <MessageCircle className="w-6 h-6" />}
      </button>
    </div>
  );
}
""")


# ── PRODUCT CATALOG PAGE ───────────────────────────────────────────────────────
w("features/products/ProductCatalogPage.tsx", """
import { useEffect, useState } from 'react';
import { Plus, Package, Search } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Badge } from '@/components/ui/Badge';
import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { formatCurrency } from '@/utils/helpers';
import { useAuth } from '@/hooks/useAuth';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Product { id: string; name: string; code: string | null; category: string | null; unit: string; price: string; currency: string; tax_percent: string; is_active: number; description: string | null; }

const schema = z.object({
  name: z.string().min(1), code: z.string().optional(), description: z.string().optional(),
  category: z.string().optional(), unit: z.string().default('unit'),
  price: z.coerce.number().min(0), tax_percent: z.coerce.number().default(0),
  discount_percent: z.coerce.number().default(0),
});
type FormData = z.infer<typeof schema>;

const UNIT_OPTIONS = ['unit', 'hour', 'day', 'month', 'year', 'kg', 'litre', 'piece', 'pack'].map(v => ({ value: v, label: v }));

export default function ProductCatalogPage() {
  const { user } = useAuth();
  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState('');
  const [catFilter, setCatFilter] = useState('');
  const canManage = (user?.hierarchy_level ?? 0) >= 2;
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchProducts() {
    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (catFilter) params.set('category', catFilter);
    const [prodRes, catRes] = await Promise.all([
      api.get<{ items: Product[] }>(`/products?${params}`),
      api.get<{ categories: string[] }>('/products/categories'),
    ]);
    setProducts(prodRes.data.items); setCategories(catRes.data.categories); setLoading(false);
  }

  useEffect(() => { fetchProducts(); }, [search, catFilter]);

  async function onSubmit(data: FormData) {
    try { await api.post('/products', data); toast.success('Product added'); setShowForm(false); reset(); fetchProducts(); }
    catch { toast.error('Failed to add product'); }
  }

  async function toggleActive(p: Product) {
    await api.put(`/products/${p.id}`, { is_active: p.is_active ? 0 : 1 });
    fetchProducts();
  }

  const catOptions = categories.map(c => ({ value: c, label: c }));

  return (
    <div>
      <PageHeader title="Product Catalog" subtitle={`${products.length} products`}
        action={canManage ? <Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> Add Product</Button> : undefined}
      />
      <div className="flex flex-wrap gap-3 mb-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search products..." className="pl-9 pr-4 py-2 text-sm border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 w-52" />
        </div>
        {catOptions.length > 0 && (
          <Select options={catOptions} value={catFilter} onChange={(e) => setCatFilter(e.target.value)} placeholder="All categories" className="text-sm py-1.5" />
        )}
      </div>

      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {products.length === 0 && <p className="col-span-4 text-center text-gray-400 py-16">No products in catalog yet</p>}
          {products.map((p) => (
            <Card key={p.id}>
              <div className="flex items-start justify-between mb-2">
                <div className="flex items-center gap-2">
                  <Package className="w-5 h-5 text-primary-500 flex-shrink-0" />
                  <div>
                    <p className="font-semibold text-gray-900 text-sm">{p.name}</p>
                    {p.code && <p className="text-xs text-gray-400 font-mono">{p.code}</p>}
                  </div>
                </div>
                {canManage && <button onClick={() => toggleActive(p)} className={`text-xs ${p.is_active ? 'text-green-600' : 'text-gray-400'}`}>{p.is_active ? 'Active' : 'Inactive'}</button>}
              </div>
              {p.category && <p className="text-xs text-gray-500 mb-2 capitalize">{p.category}</p>}
              {p.description && <p className="text-xs text-gray-400 mb-3 line-clamp-2">{p.description}</p>}
              <div className="flex items-center justify-between mt-auto">
                <span className="text-lg font-bold text-primary-600">{formatCurrency(p.price, p.currency)}</span>
                <span className="text-xs text-gray-400">per {p.unit}</span>
              </div>
              {parseFloat(p.tax_percent) > 0 && <p className="text-xs text-gray-400 mt-1">+{p.tax_percent}% tax</p>}
            </Card>
          ))}
        </div>
      )}

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Add Product" size="lg">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Input label="Product Name *" error={errors.name?.message} {...register('name')} />
            <Input label="Product Code" {...register('code')} />
            <Input label="Category" placeholder="e.g. Software, Service" {...register('category')} />
            <Select label="Unit" options={UNIT_OPTIONS} {...register('unit')} />
            <Input label="Price (INR) *" type="number" {...register('price')} />
            <Input label="Tax %" type="number" {...register('tax_percent')} />
            <Input label="Discount %" type="number" {...register('discount_percent')} />
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Description</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={3} {...register('description')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Add Product</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
""")


# ── 2FA SETTINGS PAGE ─────────────────────────────────────────────────────────
w("features/security/TwoFactorPage.tsx", """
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
""")


# ── DEAL APPROVALS PAGE ────────────────────────────────────────────────────────
w("features/deal-approvals/DealApprovalsPage.tsx", """
import { useEffect, useState } from 'react';
import { CheckCircle2, XCircle, Clock } from 'lucide-react';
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
""")


# ── COMPARISON REPORTS PAGE ────────────────────────────────────────────────────
w("features/comparison/ComparisonPage.tsx", """
import { useEffect, useState } from 'react';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import { formatCurrency } from '@/utils/helpers';
import api from '@/utils/api';

interface Metric { current: number; previous: number; change_pct: number; }
interface CompData { period: string; current_label: string; previous_label: string; metrics: { leads: Metric; revenue: Metric; calls: Metric; conversions: Metric; }; }

function MetricCard({ label, data, isCurrency = false }: { label: string; data: Metric; isCurrency?: boolean }) {
  const up = data.change_pct > 0;
  const down = data.change_pct < 0;
  const fmt = (v: number) => isCurrency ? formatCurrency(v) : v.toLocaleString('en-IN');
  return (
    <Card>
      <p className="text-sm text-gray-500 mb-2">{label}</p>
      <div className="flex items-end justify-between">
        <div>
          <p className="text-2xl font-bold text-gray-900">{fmt(data.current)}</p>
          <p className="text-xs text-gray-400 mt-0.5">vs {fmt(data.previous)} prev period</p>
        </div>
        <div className={`flex items-center gap-1 text-sm font-semibold px-2 py-1 rounded-lg ${up ? 'bg-green-50 text-green-700' : down ? 'bg-red-50 text-red-700' : 'bg-gray-50 text-gray-500'}`}>
          {up ? <TrendingUp className="w-4 h-4" /> : down ? <TrendingDown className="w-4 h-4" /> : <Minus className="w-4 h-4" />}
          {Math.abs(data.change_pct)}%
        </div>
      </div>
    </Card>
  );
}

export default function ComparisonPage() {
  const [data, setData] = useState<CompData | null>(null);
  const [loading, setLoading] = useState(true);
  const [period, setPeriod] = useState('monthly');

  useEffect(() => {
    setLoading(true);
    api.get<CompData>(`/comparison?period=${period}`).then(r => setData(r.data)).finally(() => setLoading(false));
  }, [period]);

  return (
    <div>
      <PageHeader title="Period Comparison" subtitle="Current vs previous performance" />
      <div className="flex rounded-lg border border-gray-200 overflow-hidden w-fit mb-6">
        {['weekly', 'monthly', 'quarterly'].map((p) => (
          <button key={p} onClick={() => setPeriod(p)} className={`px-4 py-2 text-sm font-medium capitalize transition-colors ${period === p ? 'bg-primary-600 text-white' : 'text-gray-600 hover:bg-gray-50'}`}>{p}</button>
        ))}
      </div>

      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : data && (
        <div className="space-y-4">
          <div className="text-sm text-gray-500 bg-gray-50 rounded-lg px-4 py-2 inline-block">
            Comparing <strong>{data.current_label}</strong> vs <strong>{data.previous_label}</strong>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <MetricCard label="New Leads" data={data.metrics.leads} />
            <MetricCard label="Revenue" data={data.metrics.revenue} isCurrency />
            <MetricCard label="Calls Made" data={data.metrics.calls} />
            <MetricCard label="Conversions" data={data.metrics.conversions} />
          </div>
        </div>
      )}
    </div>
  );
}
""")


# ── TEAM AVAILABILITY PAGE ─────────────────────────────────────────────────────
w("features/team/TeamAvailabilityPage.tsx", """
import { useEffect, useState } from 'react';
import { Users, CheckCircle, XCircle, Clock } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Spinner } from '@/components/ui/Spinner';
import api from '@/utils/api';

interface TeamMember { user_id: string; name: string; department: string | null; status: string; checked_in: boolean; checked_out: boolean; hours_worked: number | null; }
interface AvailabilityData { date: string; team: TeamMember[]; summary: Record<string, number>; }

export default function TeamAvailabilityPage() {
  const [data, setData] = useState<AvailabilityData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<AvailabilityData>('/team-availability').then(r => setData(r.data)).finally(() => setLoading(false));
    const id = setInterval(() => { api.get<AvailabilityData>('/team-availability').then(r => setData(r.data)); }, 60000);
    return () => clearInterval(id);
  }, []);

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;
  if (!data) return null;

  const getStatusColor = (s: string) => {
    if (s === 'present') return 'bg-green-100 text-green-700';
    if (s.includes('on_leave')) return 'bg-orange-100 text-orange-700';
    if (s === 'work_from_home') return 'bg-blue-100 text-blue-700';
    return 'bg-gray-100 text-gray-500';
  };

  return (
    <div>
      <PageHeader title="Team Availability" subtitle={`Today, ${data.date}`} />
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        {[
          { label: 'Present', count: data.summary['present'] ?? 0, icon: <CheckCircle className="w-5 h-5 text-green-500" /> },
          { label: 'On Leave', count: data.summary['on_leave'] ?? 0, icon: <XCircle className="w-5 h-5 text-orange-500" /> },
          { label: 'WFH', count: data.summary['work_from_home'] ?? 0, icon: <Users className="w-5 h-5 text-blue-500" /> },
          { label: 'Unknown', count: data.summary['unknown'] ?? 0, icon: <Clock className="w-5 h-5 text-gray-400" /> },
        ].map(({ label, count, icon }) => (
          <Card key={label}><div className="flex items-center justify-between"><div><p className="text-sm text-gray-500">{label}</p><p className="text-2xl font-bold mt-1">{count}</p></div>{icon}</div></Card>
        ))}
      </div>
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 divide-y divide-gray-100">
        {data.team.map((m) => (
          <div key={m.user_id} className="flex items-center justify-between px-4 py-3">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-semibold text-sm flex-shrink-0">
                {m.name.charAt(0)}
              </div>
              <div>
                <p className="font-medium text-gray-900 text-sm">{m.name}</p>
                <p className="text-xs text-gray-400">{m.department ?? '—'}</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              {m.hours_worked && <span className="text-xs text-gray-500 font-medium">{m.hours_worked}h</span>}
              <span className={`text-xs font-semibold px-2 py-1 rounded-full capitalize ${getStatusColor(m.status)}`}>
                {m.status.replace(/_/g, ' ')}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
""")


# ── NOTIFICATION SETTINGS PAGE ─────────────────────────────────────────────────
w("features/notification-settings/NotificationSettingsPage.tsx", """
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
""")


# ── QR CODE PAGE ────────────────────────────────────────────────────────────────
w("features/qr/QRPage.tsx", """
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
""")


# ── BOOKING PAGE (public-facing) ───────────────────────────────────────────────
w("features/booking/BookingManagePage.tsx", """
import { useEffect, useState } from 'react';
import { Plus, Calendar, Copy } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Slot { id: string; slug: string; title: string; duration_minutes: number; booking_url: string; is_active: number; }

const schema = z.object({
  title: z.string().min(1), description: z.string().optional(),
  duration_minutes: z.coerce.number().default(30),
  available_days: z.string().default('1,2,3,4,5'),
  start_time: z.string().default('09:00'), end_time: z.string().default('17:00'),
});
type FormData = z.infer<typeof schema>;

export default function BookingManagePage() {
  const [slots, setSlots] = useState<Slot[]>([]);
  const [bookings, setBookings] = useState<unknown[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchData() {
    const [slotsRes, bookRes] = await Promise.all([api.get<{ items: Slot[] }>('/booking/slots'), api.get<{ items: unknown[] }>('/booking/my-bookings')]);
    setSlots(slotsRes.data.items); setBookings(bookRes.data.items); setLoading(false);
  }
  useEffect(() => { fetchData(); }, []);

  async function onSubmit(data: FormData) {
    try { await api.post('/booking/slots', data); toast.success('Booking page created'); setShowForm(false); reset(); fetchData(); }
    catch { toast.error('Failed'); }
  }

  function copyLink(url: string) {
    const full = `${window.location.origin}${url}`;
    navigator.clipboard.writeText(full); toast.success('Link copied!');
  }

  return (
    <div>
      <PageHeader title="Meeting Scheduler" subtitle="Let leads book meetings directly"
        action={<Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> Create Booking Page</Button>}
      />
      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {slots.map(slot => (
              <Card key={slot.id}>
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <Calendar className="w-5 h-5 text-primary-500" />
                    <div>
                      <p className="font-semibold text-gray-900">{slot.title}</p>
                      <p className="text-xs text-gray-400">{slot.duration_minutes} min · /{slot.slug}</p>
                    </div>
                  </div>
                  <span className={`text-xs font-medium ${slot.is_active ? 'text-green-600' : 'text-gray-400'}`}>{slot.is_active ? 'Active' : 'Inactive'}</span>
                </div>
                <div className="flex gap-2">
                  <Button size="sm" variant="secondary" onClick={() => copyLink(slot.booking_url)} className="flex-1 justify-center">
                    <Copy className="w-3.5 h-3.5" /> Copy Link
                  </Button>
                  <a href={slot.booking_url} target="_blank" rel="noopener noreferrer" className="flex-1">
                    <Button size="sm" variant="ghost" className="w-full justify-center">Preview</Button>
                  </a>
                </div>
              </Card>
            ))}
            {slots.length === 0 && <p className="col-span-2 text-center text-gray-400 py-8">No booking pages yet</p>}
          </div>
          {bookings.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">Recent Bookings ({bookings.length})</h3>
              <div className="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100">
                {(bookings as Array<{ id: string; guest_name: string; guest_email: string; booked_date: string; booked_time: string; status: string }>).map(b => (
                  <div key={b.id} className="flex items-center justify-between px-4 py-3 text-sm">
                    <div>
                      <p className="font-medium text-gray-900">{b.guest_name}</p>
                      <p className="text-gray-400">{b.guest_email} · {b.booked_date} {b.booked_time}</p>
                    </div>
                    <span className={`text-xs font-medium capitalize ${b.status === 'confirmed' ? 'text-green-600' : 'text-gray-400'}`}>{b.status}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Create Booking Page">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Page Title *" placeholder="e.g. 30-min Discovery Call" error={errors.title?.message} {...register('title')} />
          <div><label className="text-sm font-medium text-gray-700">Description</label><textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('description')} /></div>
          <div className="grid grid-cols-3 gap-3">
            <Input label="Duration (min)" type="number" {...register('duration_minutes')} />
            <Input label="Start Time" type="time" {...register('start_time')} />
            <Input label="End Time" type="time" {...register('end_time')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Create</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
""")


# ── EMAIL TRACKING PAGE ────────────────────────────────────────────────────────
w("features/email-tracking/EmailTrackingPage.tsx", """
import { useEffect, useState } from 'react';
import { Mail, Eye } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Card } from '@/components/ui/Card';
import { StatCard } from '@/components/ui/Card';
import { Table } from '@/components/ui/Table';
import { Spinner } from '@/components/ui/Spinner';
import { formatDateTime } from '@/utils/helpers';
import api from '@/utils/api';

interface TrackedEmail { id: string; to_email: string; subject: string; open_count: number; first_opened_at: string | null; sent_at: string; }
interface Stats { total_sent: number; total_opens: number; unique_opens: number; open_rate: number; }

export default function EmailTrackingPage() {
  const [emails, setEmails] = useState<TrackedEmail[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get<{ items: TrackedEmail[] }>('/email-tracking'),
      api.get<Stats>('/email-tracking/stats'),
    ]).then(([e, s]) => { setEmails(e.data.items); setStats(s.data); }).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;

  const columns = [
    { key: 'to_email', header: 'To', render: (r: TrackedEmail) => <span className="font-medium">{r.to_email}</span> },
    { key: 'subject', header: 'Subject', render: (r: TrackedEmail) => <span className="text-sm">{r.subject}</span> },
    { key: 'sent_at', header: 'Sent', render: (r: TrackedEmail) => formatDateTime(r.sent_at) },
    { key: 'open_count', header: 'Opens', render: (r: TrackedEmail) => (
      <span className={`flex items-center gap-1 font-semibold ${r.open_count > 0 ? 'text-green-600' : 'text-gray-400'}`}>
        <Eye className="w-3.5 h-3.5" /> {r.open_count}
      </span>
    )},
    { key: 'first_opened_at', header: 'First Opened', render: (r: TrackedEmail) => r.first_opened_at ? formatDateTime(r.first_opened_at) : <span className="text-gray-400">Not yet</span> },
  ];

  return (
    <div>
      <PageHeader title="Email Tracking" subtitle="Track when leads open your emails" />
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <StatCard title="Emails Sent" value={stats.total_sent} icon={<Mail className="w-5 h-5" />} />
          <StatCard title="Total Opens" value={stats.total_opens} icon={<Eye className="w-5 h-5" />} color="bg-green-50 text-green-600" />
          <StatCard title="Unique Opens" value={stats.unique_opens} icon={<Eye className="w-5 h-5" />} color="bg-blue-50 text-blue-600" />
          <StatCard title="Open Rate" value={`${stats.open_rate}%`} icon={<Mail className="w-5 h-5" />} color="bg-purple-50 text-purple-600" />
        </div>
      )}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={emails} loading={false} keyExtractor={(r) => r.id} emptyMessage="No tracked emails yet" />
      </div>
    </div>
  );
}
""")


# ── DASHBOARD BUILDER PAGE ─────────────────────────────────────────────────────
w("features/dashboard-builder/DashboardBuilderPage.tsx", """
import { useEffect, useState } from 'react';
import { Plus, Trash2, LayoutDashboard } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card, StatCard } from '@/components/ui/Card';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/utils/api';
import toast from 'react-hot-toast';
import { formatCurrency } from '@/utils/helpers';

interface Widget { id: string; widget_type: string; title: string; config: Record<string, string>; width: number; height: number; }
interface WidgetData { value: number | string; label: string; }
interface Meta { widget_types: string[]; metrics: string[]; }

const schema = z.object({
  widget_type: z.string().default('stat_card'),
  title: z.string().min(1),
  metric: z.string().default('lead_count'),
  width: z.coerce.number().default(4),
});
type FormData = z.infer<typeof schema>;

function WidgetPreview({ widget }: { widget: Widget }) {
  const [data, setData] = useState<WidgetData | null>(null);
  useEffect(() => { api.get<WidgetData>(`/dashboard-builder/data/${widget.id}`).then(r => setData(r.data)).catch(() => {}); }, [widget.id]);
  if (!data) return <Card><Spinner /></Card>;
  return <StatCard title={widget.title} value={widget.config.metric === 'revenue' || widget.config.metric === 'deal_value' ? formatCurrency(Number(data.value)) : data.value} icon={<LayoutDashboard className="w-5 h-5" />} />;
}

export default function DashboardBuilderPage() {
  const [widgets, setWidgets] = useState<Widget[]>([]);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchWidgets() {
    const [wr, mr] = await Promise.all([api.get<{ items: Widget[] }>('/dashboard-builder'), api.get<Meta>('/dashboard-builder/meta')]);
    setWidgets(wr.data.items); setMeta(mr.data); setLoading(false);
  }
  useEffect(() => { fetchWidgets(); }, []);

  async function onSubmit(data: FormData) {
    try {
      await api.post('/dashboard-builder', { widget_type: data.widget_type, title: data.title, config: { metric: data.metric }, width: data.width });
      toast.success('Widget added'); setShowForm(false); reset(); fetchWidgets();
    } catch { toast.error('Failed'); }
  }

  async function deleteWidget(id: string) {
    await api.delete(`/dashboard-builder/${id}`); toast.success('Removed'); fetchWidgets();
  }

  const typeOptions = (meta?.widget_types ?? []).map(t => ({ value: t, label: t.replace('_', ' ') }));
  const metricOptions = (meta?.metrics ?? []).map(m => ({ value: m, label: m.replace(/_/g, ' ') }));

  return (
    <div>
      <PageHeader title="Dashboard Builder" subtitle="Customize your personal dashboard"
        action={<Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> Add Widget</Button>}
      />
      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="space-y-4">
          {widgets.length === 0 && <div className="text-center py-16 text-gray-400"><LayoutDashboard className="w-12 h-12 mx-auto mb-3 opacity-30" /><p>No widgets yet. Add your first one!</p></div>}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {widgets.map(w => (
              <div key={w.id} className="relative group">
                <WidgetPreview widget={w} />
                <button onClick={() => deleteWidget(w.id)} className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 p-1 bg-red-100 text-red-600 rounded-lg transition-opacity hover:bg-red-200">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Add Dashboard Widget">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Widget Title *" error={errors.title?.message} {...register('title')} />
          <Select label="Widget Type" options={typeOptions} {...register('widget_type')} />
          <Select label="Metric" options={metricOptions} {...register('metric')} />
          <Input label="Width (1-12 columns)" type="number" min="2" max="12" {...register('width')} />
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Add Widget</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
""")


# ── DOCUMENT MANAGER COMPONENT ─────────────────────────────────────────────────
w("components/shared/DocumentManager.tsx", """
import { useEffect, useState, useRef } from 'react';
import { Upload, Download, Trash2, File, FileText, FileSpreadsheet, Image } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Spinner } from '@/components/ui/Spinner';
import { formatDateTime } from '@/utils/helpers';
import api from '@/utils/api';
import toast from 'react-hot-toast';

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

interface Doc { id: string; name: string; file_path: string; file_size: number; mime_type: string; created_at: string; }

function FileIcon({ mime }: { mime: string }) {
  if (mime.includes('pdf')) return <FileText className="w-5 h-5 text-red-500" />;
  if (mime.includes('spreadsheet') || mime.includes('excel')) return <FileSpreadsheet className="w-5 h-5 text-green-500" />;
  if (mime.includes('image')) return <Image className="w-5 h-5 text-blue-500" />;
  return <File className="w-5 h-5 text-gray-400" />;
}

export function DocumentManager({ entityType, entityId }: { entityType: string; entityId: string }) {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  async function fetchDocs() {
    const res = await api.get<{ items: Doc[] }>(`/documents?entity_type=${entityType}&entity_id=${entityId}`).finally(() => setLoading(false));
    setDocs(res.data.items);
  }
  useEffect(() => { fetchDocs(); }, [entityType, entityId]);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]; if (!file) return;
    setUploading(true);
    try {
      const form = new FormData(); form.append('file', file);
      await api.post(`/documents?entity_type=${entityType}&entity_id=${entityId}`, form, { headers: { 'Content-Type': 'multipart/form-data' } });
      toast.success('File uploaded'); fetchDocs();
    } catch { toast.error('Upload failed'); }
    finally { setUploading(false); e.target.value = ''; }
  }

  async function deleteDoc(id: string) {
    await api.delete(`/documents/${id}`); toast.success('Deleted'); fetchDocs();
  }

  function downloadDoc(doc: Doc) {
    const token = localStorage.getItem('access_token');
    fetch(`${BASE_URL}${doc.file_path}`, { headers: { Authorization: `Bearer ${token ?? ''}` } })
      .then(r => r.blob()).then(blob => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = doc.name; a.click(); });
  }

  const formatSize = (bytes: number) => bytes < 1024 * 1024 ? `${(bytes / 1024).toFixed(0)} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <p className="text-sm font-semibold text-gray-700">Documents ({docs.length})</p>
        <Button size="sm" variant="secondary" loading={uploading} onClick={() => inputRef.current?.click()}>
          <Upload className="w-3.5 h-3.5" /> Upload
        </Button>
        <input ref={inputRef} type="file" className="hidden" onChange={handleUpload} />
      </div>
      {loading ? <Spinner className="mx-auto" /> : docs.length === 0 ? (
        <p className="text-xs text-gray-400 text-center py-4">No documents attached</p>
      ) : (
        <div className="space-y-2">
          {docs.map(doc => (
            <div key={doc.id} className="flex items-center gap-3 p-2 bg-gray-50 rounded-lg">
              <FileIcon mime={doc.mime_type} />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-800 truncate">{doc.name}</p>
                <p className="text-xs text-gray-400">{formatSize(doc.file_size)} · {formatDateTime(doc.created_at)}</p>
              </div>
              <div className="flex gap-1">
                <button onClick={() => downloadDoc(doc)} className="p-1 text-gray-400 hover:text-primary-600"><Download className="w-4 h-4" /></button>
                <button onClick={() => deleteDoc(doc.id)} className="p-1 text-gray-400 hover:text-red-600"><Trash2 className="w-4 h-4" /></button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
""")


# ── TASK COMMENTS COMPONENT ────────────────────────────────────────────────────
w("components/shared/TaskComments.tsx", """
import { useEffect, useState } from 'react';
import { Send } from 'lucide-react';
import { timeAgo } from '@/utils/helpers';
import { useAuth } from '@/hooks/useAuth';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Comment { id: string; user_id: string; content: string; author_name: string; created_at: string; }

export function TaskComments({ taskId }: { taskId: string }) {
  const { user } = useAuth();
  const [comments, setComments] = useState<Comment[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);

  async function fetchComments() {
    const res = await api.get<{ items: Comment[] }>(`/task-comments/${taskId}`);
    setComments(res.data.items);
  }
  useEffect(() => { fetchComments(); }, [taskId]);

  async function addComment() {
    if (!input.trim()) return;
    setSending(true);
    try {
      const mentionRegex = /@\[([^\]]+)\]\(([^)]+)\)/g;
      const mentions: string[] = [];
      let match;
      while ((match = mentionRegex.exec(input)) !== null) mentions.push(match[2]);
      await api.post(`/task-comments/${taskId}`, { content: input, mentions: mentions.length ? mentions : null });
      setInput(''); fetchComments();
    } catch { toast.error('Failed to add comment'); }
    finally { setSending(false); }
  }

  return (
    <div>
      <p className="text-sm font-semibold text-gray-700 mb-3">Comments ({comments.length})</p>
      <div className="space-y-3 mb-3 max-h-48 overflow-y-auto">
        {comments.length === 0 && <p className="text-xs text-gray-400">No comments yet</p>}
        {comments.map(c => (
          <div key={c.id} className="flex gap-2">
            <div className="w-7 h-7 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-semibold text-xs flex-shrink-0">{c.author_name.charAt(0)}</div>
            <div className="flex-1 bg-gray-50 rounded-lg px-3 py-2">
              <div className="flex items-center gap-2 mb-0.5">
                <span className="text-xs font-semibold text-gray-700">{c.author_name}</span>
                <span className="text-[10px] text-gray-400">{timeAgo(c.created_at)}</span>
              </div>
              <p className="text-xs text-gray-700">{c.content}</p>
            </div>
          </div>
        ))}
      </div>
      <div className="flex gap-2">
        <input type="text" value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && addComment()}
          placeholder="Add a comment... (use @mention to notify)" className="flex-1 text-xs border border-gray-200 rounded-lg px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-primary-500" />
        <button onClick={addComment} disabled={sending || !input.trim()} className="p-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 text-xs">
          <Send className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
}
""")


print("\nAll v4 frontend pages and components written!")
