import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Calendar, Clock, User } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Spinner } from '@/components/ui/Spinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import axios from 'axios';
import toast from 'react-hot-toast';

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';
const publicApi = axios.create({ baseURL: `${BASE_URL}/api/v1` });

interface SlotInfo {
  slug: string; title: string; description: string | null;
  duration_minutes: number; available_days: string;
  start_time: string; end_time: string; host_name: string;
}

const schema = z.object({
  guest_name: z.string().min(1, 'Name required'),
  guest_email: z.string().email('Valid email required'),
  guest_phone: z.string().optional(),
  booked_date: z.string().min(1, 'Date required'),
  booked_time: z.string().min(1, 'Time required'),
  notes: z.string().optional(),
});
type FormData = z.infer<typeof schema>;

function generateTimeSlots(start: string, end: string, duration: number): string[] {
  const slots: string[] = [];
  const [sh, sm] = start.split(':').map(Number);
  const [eh, em] = end.split(':').map(Number);
  let cur = sh * 60 + sm;
  const endMin = eh * 60 + em;
  while (cur + duration <= endMin) {
    const h = Math.floor(cur / 60);
    const m = cur % 60;
    slots.push(`${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}`);
    cur += duration;
  }
  return slots;
}

export default function PublicBookingPage() {
  const { slug } = useParams<{ slug: string }>();
  const [slot, setSlot] = useState<SlotInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [booked, setBooked] = useState(false);
  const [notFound, setNotFound] = useState(false);

  const { register, handleSubmit, watch, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });
  const selectedDate = watch('booked_date');

  useEffect(() => {
    publicApi.get<SlotInfo>(`/booking/public/${slug}`)
      .then(r => setSlot(r.data))
      .catch(() => setNotFound(true))
      .finally(() => setLoading(false));
  }, [slug]);

  async function onSubmit(data: FormData) {
    try {
      await publicApi.post(`/booking/public/${slug}/book`, data);
      setBooked(true);
    } catch {
      toast.error('Failed to book. This slot may already be taken.');
    }
  }

  if (loading) return <div className="min-h-screen flex items-center justify-center"><Spinner size="lg" /></div>;

  if (notFound) return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center"><h1 className="text-2xl font-bold text-gray-800 mb-2">Page Not Found</h1><p className="text-gray-500">This booking page doesn't exist or is no longer active.</p></div>
    </div>
  );

  if (booked) return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-green-50 to-emerald-50">
      <div className="text-center bg-white rounded-2xl shadow-xl p-10 max-w-md w-full mx-4">
        <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <Calendar className="w-8 h-8 text-green-600" />
        </div>
        <h1 className="text-2xl font-bold text-gray-900 mb-2">Booking Confirmed!</h1>
        <p className="text-gray-500">Your meeting with <strong>{slot?.host_name}</strong> has been scheduled. You'll receive a confirmation email shortly.</p>
      </div>
    </div>
  );

  const timeSlots = slot ? generateTimeSlots(slot.start_time, slot.end_time, slot.duration_minutes) : [];

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-50 to-blue-50 py-10 px-4">
      <div className="max-w-lg mx-auto">
        <div className="bg-white rounded-2xl shadow-xl overflow-hidden">
          <div className="bg-primary-600 px-6 py-8 text-white">
            <div className="w-12 h-12 bg-white/20 rounded-xl flex items-center justify-center mb-4">
              <Calendar className="w-6 h-6 text-white" />
            </div>
            <h1 className="text-2xl font-bold mb-1">{slot?.title}</h1>
            {slot?.description && <p className="text-primary-100 text-sm">{slot.description}</p>}
            <div className="flex items-center gap-4 mt-4 text-sm text-primary-100">
              <span className="flex items-center gap-1"><Clock className="w-4 h-4" /> {slot?.duration_minutes} min</span>
              <span className="flex items-center gap-1"><User className="w-4 h-4" /> {slot?.host_name}</span>
            </div>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="p-6 space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <Input label="Your Name *" error={errors.guest_name?.message} {...register('guest_name')} />
              <Input label="Email *" type="email" error={errors.guest_email?.message} {...register('guest_email')} />
              <Input label="Phone" {...register('guest_phone')} />
              <Input label="Date *" type="date" error={errors.booked_date?.message}
                min={new Date().toISOString().split('T')[0]}
                {...register('booked_date')} />
            </div>

            {selectedDate && timeSlots.length > 0 && (
              <div>
                <label className="text-sm font-medium text-gray-700 block mb-2">Select Time *</label>
                <div className="grid grid-cols-4 gap-2">
                  {timeSlots.map(t => (
                    <label key={t} className="cursor-pointer">
                      <input type="radio" value={t} className="sr-only peer" {...register('booked_time')} />
                      <div className="text-center py-2 px-1 rounded-lg border border-gray-200 text-sm peer-checked:border-primary-600 peer-checked:bg-primary-50 peer-checked:text-primary-700 hover:border-primary-300 transition-colors">
                        {t}
                      </div>
                    </label>
                  ))}
                </div>
                {errors.booked_time && <p className="text-xs text-red-600 mt-1">{errors.booked_time.message}</p>}
              </div>
            )}

            <div>
              <label className="text-sm font-medium text-gray-700">Notes (optional)</label>
              <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('notes')} />
            </div>

            <Button type="submit" loading={isSubmitting} className="w-full justify-center" size="lg">
              Confirm Booking
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
}
