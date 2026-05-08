import { useEffect, useState } from 'react';
import { Users, UserCheck, UserX, UserPlus } from 'lucide-react';
import { StatCard, Card } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import { Badge } from '@/components/ui/Badge';
import api from '@/utils/api';
import type { User, PaginatedResponse } from '@/types';

export default function HRDashboard() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<PaginatedResponse<User>>('/users?limit=50')
      .then((r) => setUsers(r.data.items))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex justify-center py-16"><Spinner size="lg" /></div>;

  const active = users.filter((u) => u.status === 'active').length;
  const suspended = users.filter((u) => u.status === 'suspended').length;
  const now = new Date();
  const thisMonth = users.filter((u) => {
    const d = new Date(u.created_at);
    return d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear();
  }).length;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">HR Dashboard</h1>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Employees" value={users.length} icon={<Users className="w-5 h-5" />} />
        <StatCard title="Active" value={active} icon={<UserCheck className="w-5 h-5" />} color="bg-green-50 text-green-600" />
        <StatCard title="Suspended" value={suspended} icon={<UserX className="w-5 h-5" />} color="bg-red-50 text-red-600" />
        <StatCard title="New This Month" value={thisMonth} icon={<UserPlus className="w-5 h-5" />} color="bg-blue-50 text-blue-600" />
      </div>

      <Card padding={false}>
        <div className="px-6 py-4 border-b border-gray-100">
          <h3 className="text-base font-semibold text-gray-800">Employee Directory</h3>
        </div>
        <table className="min-w-full text-sm">
          <thead className="bg-gray-50">
            <tr>
              {['Name', 'Email', 'Department', 'Role', 'Status'].map((h) => (
                <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {users.map((u) => (
              <tr key={u.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 font-medium text-gray-900">{u.full_name}</td>
                <td className="px-4 py-3 text-gray-600">{u.email}</td>
                <td className="px-4 py-3 text-gray-600">{u.department ?? '—'}</td>
                <td className="px-4 py-3 text-gray-600">{u.role?.name ?? '—'}</td>
                <td className="px-4 py-3"><Badge status={u.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
