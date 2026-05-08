import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Button } from '@/components/ui/Button';
import api from '@/utils/api';
import toast from 'react-hot-toast';
import { AxiosError } from 'axios';

const schema = z.object({
  contact_name: z.string().min(1, 'Name is required'),
  company_name: z.string().optional(),
  email: z.string().email('Invalid email').optional().or(z.literal('')),
  phone: z.string().optional(),
  source: z.string().min(1, 'Source is required'),
  status: z.string().default('new'),
  priority: z.string().default('medium'),
  notes: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

interface Props {
  onSuccess: () => void;
  onCancel: () => void;
}

const SOURCE_OPTIONS = [
  { value: 'cold_call', label: 'Cold Call' },
  { value: 'website', label: 'Website' },
  { value: 'referral', label: 'Referral' },
  { value: 'social_media', label: 'Social Media' },
  { value: 'campaign', label: 'Campaign' },
  { value: 'walk_in', label: 'Walk In' },
  { value: 'other', label: 'Other' },
];

const STATUS_OPTIONS = [
  { value: 'new', label: 'New' },
  { value: 'contacted', label: 'Contacted' },
  { value: 'interested', label: 'Interested' },
];

const PRIORITY_OPTIONS = [
  { value: 'low', label: 'Low' },
  { value: 'medium', label: 'Medium' },
  { value: 'high', label: 'High' },
];

export default function LeadForm({ onSuccess, onCancel }: Props) {
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { status: 'new', priority: 'medium' },
  });

  async function onSubmit(data: FormData) {
    try {
      await api.post('/leads', data);
      toast.success('Lead created');
      onSuccess();
    } catch (err) {
      const e = err as AxiosError<{ detail: { message: string } }>;
      toast.error(e.response?.data?.detail?.message ?? 'Failed to create lead');
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <Input label="Contact Name *" error={errors.contact_name?.message} {...register('contact_name')} />
        <Input label="Company Name" error={errors.company_name?.message} {...register('company_name')} />
        <Input label="Email" type="email" error={errors.email?.message} {...register('email')} />
        <Input label="Phone" {...register('phone')} />
        <Select label="Source *" options={SOURCE_OPTIONS} error={errors.source?.message} {...register('source')} placeholder="Select source" />
        <Select label="Status" options={STATUS_OPTIONS} {...register('status')} />
        <Select label="Priority" options={PRIORITY_OPTIONS} {...register('priority')} />
      </div>
      <div>
        <label className="text-sm font-medium text-gray-700">Notes</label>
        <textarea
          className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
          rows={3}
          {...register('notes')}
        />
      </div>
      <div className="flex justify-end gap-3 pt-2">
        <Button type="button" variant="secondary" onClick={onCancel}>Cancel</Button>
        <Button type="submit" loading={isSubmitting}>Create Lead</Button>
      </div>
    </form>
  );
}
