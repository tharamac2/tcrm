import { useEffect, useState } from 'react';
import { Plus, MessageSquare } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Table } from '@/components/ui/Table';
import { Badge } from '@/components/ui/Badge';
import { Pagination } from '@/components/shared/Pagination';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { TaskComments } from '@/components/shared/TaskComments';
import { FilterBar } from '@/components/shared/FilterBar';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/utils/api';
import type { Task, PaginatedResponse } from '@/types';
import { formatDateTime } from '@/utils/helpers';
import { useAuth } from '@/hooks/useAuth';
import toast from 'react-hot-toast';

const schema = z.object({
  title: z.string().min(1, 'Title required'),
  assigned_to: z.string().min(1, 'Assignee required'),
  due_date: z.string().min(1, 'Due date required'),
  category: z.string().default('general'),
  priority: z.string().default('medium'),
  description: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

const STATUS_OPTIONS = [
  { value: 'pending', label: 'Pending' },
  { value: 'in_progress', label: 'In Progress' },
  { value: 'completed', label: 'Completed' },
  { value: 'overdue', label: 'Overdue' },
];

const CATEGORY_OPTIONS = [
  { value: 'call_back', label: 'Call Back' },
  { value: 'follow_up', label: 'Follow Up' },
  { value: 'send_quote', label: 'Send Quote' },
  { value: 'internal', label: 'Internal' },
  { value: 'account_review', label: 'Account Review' },
  { value: 'onboarding', label: 'Onboarding' },
  { value: 'general', label: 'General' },
];

const PRIORITY_OPTIONS = [
  { value: 'low', label: 'Low' },
  { value: 'medium', label: 'Medium' },
  { value: 'high', label: 'High' },
  { value: 'urgent', label: 'Urgent' },
];

export default function TasksPage() {
  const { user } = useAuth();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState('');
  const LIMIT = 20;

  const canCreate = (user?.hierarchy_level ?? 0) >= 2;

  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { category: 'general', priority: 'medium' },
  });

  async function fetchTasks() {
    setLoading(true);
    try {
      const params = new URLSearchParams({ page: String(page), limit: String(LIMIT) });
      if (statusFilter) params.set('status', statusFilter);
      const res = await api.get<PaginatedResponse<Task>>(`/tasks?${params}`);
      setTasks(res.data.items);
      setTotal(res.data.total_count);
      setHasNext(res.data.has_next);
    } catch {
      toast.error('Failed to load tasks');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { fetchTasks(); }, [page, statusFilter]);

  async function onSubmit(data: FormData) {
    try {
      await api.post('/tasks', { ...data, due_date: new Date(data.due_date).toISOString() });
      toast.success('Task created');
      setShowForm(false);
      reset();
      fetchTasks();
    } catch {
      toast.error('Failed to create task');
    }
  }

  async function updateStatus(taskId: string, status: string) {
    try {
      await api.patch(`/tasks/${taskId}/status`, { status });
      toast.success('Status updated');
      fetchTasks();
    } catch {
      toast.error('Failed to update status');
    }
  }

  const columns = [
    { key: 'title', header: 'Task', render: (r: Task) => <span className="font-medium text-gray-900">{r.title}</span> },
    { key: 'category', header: 'Category', render: (r: Task) => <span className="capitalize text-xs">{r.category.replace(/_/g, ' ')}</span> },
    { key: 'priority', header: 'Priority', render: (r: Task) => <Badge status={r.priority} /> },
    { key: 'status', header: 'Status', render: (r: Task) => <Badge status={r.status} /> },
    { key: 'assignee_name', header: 'Assigned To', render: (r: Task) => r.assignee_name ?? '—' },
    { key: 'due_date', header: 'Due', render: (r: Task) => formatDateTime(r.due_date) },
    {
      key: 'actions', header: '',
      render: (r: Task) => (
        <div className="flex gap-1" onClick={e => e.stopPropagation()}>
          {r.status !== 'completed' && (
            <Button size="sm" variant="ghost" onClick={() => updateStatus(r.id, 'completed')}>Done</Button>
          )}
          <button title="Comments" onClick={() => setSelectedTaskId(r.id)}
            className="p-1.5 text-gray-400 hover:text-primary-600 transition-colors">
            <MessageSquare className="w-4 h-4" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="Tasks"
        subtitle={`${total} total tasks`}
        action={
          canCreate ? (
            <Button onClick={() => setShowForm(true)}>
              <Plus className="w-4 h-4" /> New Task
            </Button>
          ) : undefined
        }
      />

      <div className="flex flex-wrap gap-3 mb-4">
        <FilterBar
          filters={[{ key: 'status', label: 'All Statuses', value: statusFilter, options: STATUS_OPTIONS, onChange: (v) => { setStatusFilter(v); setPage(1); } }]}
        />
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={tasks} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No tasks found" />
        <Pagination page={page} totalCount={total} limit={LIMIT} hasNext={hasNext} onPageChange={setPage} />
      </div>

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="New Task" size="lg">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Title *" error={errors.title?.message} {...register('title')} />
          <div className="grid grid-cols-2 gap-4">
            <Input label="Assign To (User ID) *" error={errors.assigned_to?.message} {...register('assigned_to')} />
            <Input label="Due Date *" type="datetime-local" error={errors.due_date?.message} {...register('due_date')} />
            <Select label="Category" options={CATEGORY_OPTIONS} {...register('category')} />
            <Select label="Priority" options={PRIORITY_OPTIONS} {...register('priority')} />
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Description</label>
            <textarea className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" rows={2} {...register('description')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Create Task</Button>
          </div>
        </form>
      </Modal>

      <Modal isOpen={!!selectedTaskId} onClose={() => setSelectedTaskId(null)} title="Task Comments" size="md">
        {selectedTaskId && <TaskComments taskId={selectedTaskId} />}
      </Modal>
    </div>
  );
}
