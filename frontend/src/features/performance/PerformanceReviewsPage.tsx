import { useEffect, useState } from 'react';
import { Plus, Star } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Badge } from '@/components/ui/Badge';
import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useAuth } from '@/hooks/useAuth';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Review { id: string; employee_id: string; employee_name: string; reviewer_name: string; period: string; overall_rating: number | null; status: string; created_at: string; ratings: Record<string, number>; }

const CATEGORIES = ['communication', 'teamwork', 'productivity', 'quality', 'initiative', 'attendance', 'leadership'];

const schema = z.object({
  employee_id: z.string().min(1), period: z.string().min(1),
  strengths: z.string().optional(), improvements: z.string().optional(), goals_next_period: z.string().optional(),
});
type FormData = z.infer<typeof schema>;

function StarRating({ value, onChange }: { value: number; onChange: (v: number) => void }) {
  return (
    <div className="flex gap-1">
      {[1, 2, 3, 4, 5].map((s) => (
        <button key={s} type="button" onClick={() => onChange(s)}>
          <Star className={`w-5 h-5 ${s <= value ? 'text-yellow-400 fill-yellow-400' : 'text-gray-300'}`} />
        </button>
      ))}
    </div>
  );
}

export default function PerformanceReviewsPage() {
  const { user } = useAuth();
  const [reviews, setReviews] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [ratings, setRatings] = useState<Record<string, number>>(Object.fromEntries(CATEGORIES.map(c => [c, 3])));
  const canCreate = (user?.hierarchy_level ?? 0) >= 2;
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchReviews() {
    const res = await api.get<{ items: Review[] }>('/performance-reviews').finally(() => setLoading(false));
    setReviews(res.data.items);
  }
  useEffect(() => { fetchReviews(); }, []);

  async function onSubmit(data: FormData) {
    try {
      await api.post('/performance-reviews', { ...data, ratings });
      toast.success('Review submitted'); setShowForm(false); reset(); fetchReviews();
    } catch { toast.error('Failed'); }
  }

  return (
    <div>
      <PageHeader title="Performance Reviews" subtitle="Employee evaluations and feedback"
        action={canCreate ? <Button onClick={() => setShowForm(true)}><Plus className="w-4 h-4" /> New Review</Button> : undefined}
      />
      {loading ? <div className="flex justify-center py-16"><Spinner size="lg" /></div> : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {reviews.length === 0 && <p className="col-span-3 text-center text-gray-400 py-16">No reviews yet</p>}
          {reviews.map((r) => (
            <Card key={r.id}>
              <div className="flex items-start justify-between mb-2">
                <div>
                  <p className="font-semibold text-gray-900">{r.employee_name}</p>
                  <p className="text-xs text-gray-500">Reviewed by {r.reviewer_name}</p>
                  <p className="text-xs text-gray-400">{r.period}</p>
                </div>
                <Badge status={r.status} />
              </div>
              {r.overall_rating && (
                <div className="flex items-center gap-2 mt-2">
                  <div className="flex">
                    {[1, 2, 3, 4, 5].map((s) => <Star key={s} className={`w-4 h-4 ${s <= Math.round(r.overall_rating ?? 0) ? 'text-yellow-400 fill-yellow-400' : 'text-gray-200'}`} />)}
                  </div>
                  <span className="text-sm font-bold text-gray-700">{r.overall_rating?.toFixed(1)}</span>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="New Performance Review" size="lg">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Input label="Employee ID *" error={errors.employee_id?.message} {...register('employee_id')} />
            <Input label="Period (e.g. Q2-2026) *" error={errors.period?.message} {...register('period')} />
          </div>
          <div className="space-y-3">
            <p className="text-sm font-medium text-gray-700">Ratings (1-5 stars)</p>
            {CATEGORIES.map((cat) => (
              <div key={cat} className="flex items-center justify-between">
                <span className="text-sm capitalize text-gray-600 w-32">{cat}</span>
                <StarRating value={ratings[cat] ?? 3} onChange={(v) => setRatings(prev => ({ ...prev, [cat]: v }))} />
              </div>
            ))}
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Key Strengths</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('strengths')} />
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Areas for Improvement</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('improvements')} />
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Goals for Next Period</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('goals_next_period')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Submit Review</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
