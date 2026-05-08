import { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Table } from '@/components/ui/Table';
import { Badge } from '@/components/ui/Badge';
import { Pagination } from '@/components/shared/Pagination';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/utils/api';
import type { User, Role, PaginatedResponse } from '@/types';
import { formatDate } from '@/utils/helpers';
import toast from 'react-hot-toast';

const schema = z.object({
  email: z.string().email('Invalid email'),
  full_name: z.string().min(1, 'Name required'),
  password: z.string().min(8, 'Min 8 characters'),
  role_id: z.string().min(1, 'Role required'),
  department: z.string().optional(),
  phone: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

const DEPT_OPTIONS = [
  { value: 'Sales', label: 'Sales' },
  { value: 'Finance', label: 'Finance' },
  { value: 'Marketing', label: 'Marketing' },
  { value: 'HR', label: 'HR' },
  { value: 'Operations', label: 'Operations' },
  { value: 'Management', label: 'Management' },
];

export default function UsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const LIMIT = 20;

  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) });

  async function fetchUsers() {
    setLoading(true);
    try {
      const [usersRes, rolesRes] = await Promise.all([
        api.get<PaginatedResponse<User>>(`/users?page=${page}&limit=${LIMIT}`),
        api.get<Role[]>('/roles'),
      ]);
      setUsers(usersRes.data.items);
      setTotal(usersRes.data.total_count);
      setHasNext(usersRes.data.has_next);
      setRoles(rolesRes.data);
    } catch {
      toast.error('Failed to load users');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { fetchUsers(); }, [page]);

  async function onSubmit(data: FormData) {
    try {
      await api.post('/users', data);
      toast.success('User created');
      setShowForm(false);
      reset();
      fetchUsers();
    } catch {
      toast.error('Failed to create user');
    }
  }

  const roleOptions = roles.map((r) => ({ value: r.id, label: r.name }));

  const columns = [
    { key: 'full_name', header: 'Name', render: (r: User) => <span className="font-medium text-gray-900">{r.full_name}</span> },
    { key: 'email', header: 'Email', render: (r: User) => <span className="text-gray-500">{r.email}</span> },
    { key: 'role', header: 'Role', render: (r: User) => r.role?.name ?? '—' },
    { key: 'department', header: 'Dept', render: (r: User) => r.department ?? '—' },
    { key: 'status', header: 'Status', render: (r: User) => <Badge status={r.status} /> },
    { key: 'last_login_at', header: 'Last Login', render: (r: User) => formatDate(r.last_login_at) },
  ];

  return (
    <div>
      <PageHeader
        title="Users"
        subtitle={`${total} total users`}
        action={
          <Button onClick={() => setShowForm(true)}>
            <Plus className="w-4 h-4" /> Add User
          </Button>
        }
      />

      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={users} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No users found" />
        <Pagination page={page} totalCount={total} limit={LIMIT} hasNext={hasNext} onPageChange={setPage} />
      </div>

      <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Create User" size="lg">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Input label="Full Name *" error={errors.full_name?.message} {...register('full_name')} />
            <Input label="Email *" type="email" error={errors.email?.message} {...register('email')} />
            <Input label="Password *" type="password" error={errors.password?.message} {...register('password')} />
            <Input label="Phone" {...register('phone')} />
            <Select label="Role *" options={roleOptions} placeholder="Select role" error={errors.role_id?.message} {...register('role_id')} />
            <Select label="Department" options={DEPT_OPTIONS} placeholder="Select dept" {...register('department')} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button type="submit" loading={isSubmitting}>Create User</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
