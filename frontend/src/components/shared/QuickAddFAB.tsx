import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, X, UserSquare, CheckSquare, Briefcase, Phone, MessageSquare } from 'lucide-react';

const QUICK_ACTIONS = [
  { label: 'New Lead', icon: <UserSquare className="w-4 h-4" />, path: '/leads?new=1', color: 'bg-blue-500' },
  { label: 'New Task', icon: <CheckSquare className="w-4 h-4" />, path: '/tasks?new=1', color: 'bg-green-500' },
  { label: 'New Deal', icon: <Briefcase className="w-4 h-4" />, path: '/deals?new=1', color: 'bg-purple-500' },
  { label: 'Log Call', icon: <Phone className="w-4 h-4" />, path: '/call-logs?new=1', color: 'bg-orange-500' },
  { label: 'Message', icon: <MessageSquare className="w-4 h-4" />, path: '/messages', color: 'bg-teal-500' },
];

export function QuickAddFAB() {
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();

  return (
    <div className="fixed bottom-6 right-6 z-40 flex flex-col items-end gap-3">
      {open && (
        <>
          <div className="fixed inset-0" onClick={() => setOpen(false)} />
          {QUICK_ACTIONS.map((action, i) => (
            <div key={action.label} className="flex items-center gap-2 animate-in slide-in-from-bottom-2" style={{ animationDelay: `${i * 40}ms` }}>
              <span className="bg-gray-900 text-white text-xs px-2.5 py-1 rounded-lg shadow-lg whitespace-nowrap">{action.label}</span>
              <button
                onClick={() => { navigate(action.path); setOpen(false); }}
                className={`w-11 h-11 rounded-full ${action.color} text-white shadow-lg hover:scale-110 transition-transform flex items-center justify-center`}
              >
                {action.icon}
              </button>
            </div>
          ))}
        </>
      )}

      <button
        onClick={() => setOpen((v) => !v)}
        className={`w-14 h-14 rounded-full bg-primary-600 text-white shadow-xl hover:bg-primary-700 transition-all flex items-center justify-center ${open ? 'rotate-45' : ''}`}
        aria-label="Quick Add"
      >
        {open ? <X className="w-6 h-6" /> : <Plus className="w-6 h-6" />}
      </button>
    </div>
  );
}
