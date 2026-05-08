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
