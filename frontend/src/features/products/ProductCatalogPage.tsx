import { useEffect, useState } from 'react';
import { Plus, Package, Search } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';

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
