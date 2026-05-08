import { useEffect, useState } from 'react';
import { Clock, LogIn, LogOut, CheckCircle } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Table } from '@/components/ui/Table';
import { formatDateTime } from '@/utils/helpers';
import api from '@/utils/api';
import toast from 'react-hot-toast';

interface TodayStatus { checked_in: boolean; checked_out: boolean; status: string; hours_worked: number | null; check_in: string | null; check_out: string | null; }
interface AttRecord { id: string; date: string; status: string; check_in: string | null; check_out: string | null; hours_worked: number | null; }

export default function AttendancePage() {
  const [today, setToday] = useState<TodayStatus | null>(null);
  const [records, setRecords] = useState<AttRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);

  async function fetchData() {
    const [todayRes, recordsRes] = await Promise.all([
      api.get<TodayStatus>('/attendance/today'),
      api.get<{ items: AttRecord[] }>('/attendance?limit=30'),
    ]);
    setToday(todayRes.data); setRecords(recordsRes.data.items); setLoading(false);
  }

  useEffect(() => { fetchData(); }, []);

  async function checkIn() {
    setActionLoading(true);
    try { await api.post('/attendance/check-in', {}); toast.success('Checked in!'); fetchData(); }
    catch (err: unknown) { toast.error((err as { response?: { data?: { detail?: { message?: string } } } }).response?.data?.detail?.message ?? 'Failed'); }
    finally { setActionLoading(false); }
  }

  async function checkOut() {
    setActionLoading(true);
    try { const res = await api.post<{ hours_worked: number }>('/attendance/check-out', {}); toast.success(`Checked out! Hours worked: ${res.data.hours_worked}`); fetchData(); }
    catch (err: unknown) { toast.error((err as { response?: { data?: { detail?: { message?: string } } } }).response?.data?.detail?.message ?? 'Failed'); }
    finally { setActionLoading(false); }
  }

  const columns = [
    { key: 'date', header: 'Date', render: (r: AttRecord) => <span className="font-medium">{r.date}</span> },
    { key: 'status', header: 'Status', render: (r: AttRecord) => <Badge status={r.status} label={r.status.replace('_', ' ')} /> },
    { key: 'check_in', header: 'Check In', render: (r: AttRecord) => formatDateTime(r.check_in) },
    { key: 'check_out', header: 'Check Out', render: (r: AttRecord) => formatDateTime(r.check_out) },
    { key: 'hours_worked', header: 'Hours', render: (r: AttRecord) => r.hours_worked ? `${r.hours_worked}h` : '—' },
  ];

  return (
    <div>
      <PageHeader title="Attendance" subtitle="Track your daily attendance" />

      {today && (
        <Card className="mb-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Today</p>
              <div className="flex items-center gap-4 mt-2">
                <div className="flex items-center gap-2">
                  <LogIn className="w-4 h-4 text-green-500" />
                  <span className="text-sm">{today.check_in ? formatDateTime(today.check_in) : 'Not checked in'}</span>
                </div>
                {today.check_out && (
                  <div className="flex items-center gap-2">
                    <LogOut className="w-4 h-4 text-red-500" />
                    <span className="text-sm">{formatDateTime(today.check_out)}</span>
                  </div>
                )}
                {today.hours_worked && (
                  <div className="flex items-center gap-2">
                    <Clock className="w-4 h-4 text-blue-500" />
                    <span className="text-sm font-semibold">{today.hours_worked}h worked</span>
                  </div>
                )}
              </div>
            </div>
            <div className="flex gap-3">
              {!today.checked_in && (
                <Button onClick={checkIn} loading={actionLoading}><LogIn className="w-4 h-4" /> Check In</Button>
              )}
              {today.checked_in && !today.checked_out && (
                <Button variant="secondary" onClick={checkOut} loading={actionLoading}><LogOut className="w-4 h-4" /> Check Out</Button>
              )}
              {today.checked_in && today.checked_out && (
                <div className="flex items-center gap-2 text-green-600"><CheckCircle className="w-5 h-5" /><span className="text-sm font-medium">Day complete</span></div>
              )}
            </div>
          </div>
        </Card>
      )}

      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <Table columns={columns} data={records} loading={loading} keyExtractor={(r) => r.id} emptyMessage="No attendance records" />
      </div>
    </div>
  );
}
