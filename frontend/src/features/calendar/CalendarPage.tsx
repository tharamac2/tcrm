import { useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Badge } from '@/components/ui/Badge';
import { Spinner } from '@/components/ui/Spinner';
import api from '@/utils/api';
import { format, startOfMonth, endOfMonth, eachDayOfInterval, isSameDay, parseISO, addMonths, subMonths, getDay } from 'date-fns';

interface CalEvent {
  id: string; type: string; title: string; date: string;
  status: string; priority: string; entity_id: string; entity_type: string; color: string;
}

export default function CalendarPage() {
  const [currentMonth, setCurrentMonth] = useState(new Date());
  const [events, setEvents] = useState<CalEvent[]>([]);
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState<Date | null>(null);

  useEffect(() => {
    const start = format(startOfMonth(currentMonth), 'yyyy-MM-dd');
    const end = format(endOfMonth(currentMonth), 'yyyy-MM-dd');
    setLoading(true);
    api.get<{ events: CalEvent[] }>(`/calendar?start=${start}&end=${end}`)
      .then((r) => setEvents(r.data.events))
      .finally(() => setLoading(false));
  }, [currentMonth]);

  const days = eachDayOfInterval({ start: startOfMonth(currentMonth), end: endOfMonth(currentMonth) });
  const startDow = getDay(startOfMonth(currentMonth));
  const blanks = Array(startDow).fill(null);

  function eventsOn(day: Date) {
    return events.filter((e) => {
      try { return isSameDay(parseISO(e.date), day); } catch { return false; }
    });
  }

  const selectedEvents = selected ? eventsOn(selected) : [];

  return (
    <div>
      <PageHeader title="Calendar" subtitle="Follow-ups and task due dates" />
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center justify-between mb-4">
            <button onClick={() => setCurrentMonth(subMonths(currentMonth, 1))} className="p-2 rounded-lg hover:bg-gray-100">
              <ChevronLeft className="w-4 h-4" />
            </button>
            <h2 className="font-semibold text-lg">{format(currentMonth, 'MMMM yyyy')}</h2>
            <button onClick={() => setCurrentMonth(addMonths(currentMonth, 1))} className="p-2 rounded-lg hover:bg-gray-100">
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
          <div className="grid grid-cols-7 gap-1 mb-1">
            {['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map((d) => (
              <div key={d} className="text-center text-xs font-semibold text-gray-400 py-1">{d}</div>
            ))}
          </div>
          {loading ? <div className="flex justify-center py-8"><Spinner /></div> : (
            <div className="grid grid-cols-7 gap-1">
              {blanks.map((_, i) => <div key={`b${i}`} />)}
              {days.map((day) => {
                const dayEvents = eventsOn(day);
                const isSelected = selected && isSameDay(day, selected);
                const isToday = isSameDay(day, new Date());
                return (
                  <button key={day.toISOString()} onClick={() => setSelected(day)}
                    className={`min-h-16 p-1 rounded-lg text-left transition-colors border ${
                      isSelected ? 'border-primary-400 bg-primary-50' :
                      isToday ? 'border-primary-200 bg-primary-50' : 'border-transparent hover:bg-gray-50'
                    }`}>
                    <span className={`text-xs font-medium ${isToday ? 'text-primary-700' : 'text-gray-700'}`}>
                      {format(day, 'd')}
                    </span>
                    <div className="mt-0.5 space-y-0.5">
                      {dayEvents.slice(0, 2).map((e) => (
                        <div key={e.id} className="text-[10px] truncate px-1 py-0.5 rounded" style={{ backgroundColor: e.color + '22', color: e.color }}>
                          {e.type === 'follow_up' ? 'F' : 'T'}: {e.title.replace(/^(Follow-up:|Task:)\s*/, '')}
                        </div>
                      ))}
                      {dayEvents.length > 2 && <div className="text-[10px] text-gray-400 pl-1">+{dayEvents.length - 2} more</div>}
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <h3 className="font-semibold text-gray-800 mb-3">
            {selected ? format(selected, 'EEEE, d MMMM') : 'Select a day'}
          </h3>
          {selectedEvents.length === 0 ? (
            <p className="text-sm text-gray-400">No events on this day</p>
          ) : (
            <div className="space-y-2">
              {selectedEvents.map((e) => (
                <div key={e.id} className="p-3 rounded-lg border border-gray-100 bg-gray-50">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="w-2 h-2 rounded-full flex-shrink-0" style={{ backgroundColor: e.color }} />
                    <span className="text-xs font-semibold uppercase text-gray-500">{e.type.replace('_', ' ')}</span>
                  </div>
                  <p className="text-sm font-medium text-gray-800">{e.title.replace(/^(Follow-up:|Task:)\s*/, '')}</p>
                  <div className="mt-1 flex gap-2">
                    <Badge status={e.status} />
                    <Badge status={e.priority} />
                  </div>
                </div>
              ))}
            </div>
          )}
          <div className="mt-4 pt-4 border-t border-gray-100">
            <p className="text-xs font-semibold text-gray-500 mb-2">Legend</p>
            <div className="space-y-1 text-xs text-gray-600">
              <div className="flex items-center gap-2"><span className="w-3 h-3 rounded-sm bg-yellow-400 inline-block" /> Follow-up</div>
              <div className="flex items-center gap-2"><span className="w-3 h-3 rounded-sm bg-blue-500 inline-block" /> Task</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
