import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Keyboard, X } from 'lucide-react';

const SHORTCUTS = [
  { keys: ['G', 'D'], description: 'Go to Dashboard', path: '/dashboard' },
  { keys: ['G', 'L'], description: 'Go to Leads', path: '/leads' },
  { keys: ['G', 'E'], description: 'Go to Deals', path: '/deals' },
  { keys: ['G', 'T'], description: 'Go to Tasks', path: '/tasks' },
  { keys: ['G', 'M'], description: 'Go to Messages', path: '/messages' },
  { keys: ['G', 'C'], description: 'Go to Calendar', path: '/calendar' },
  { keys: ['G', 'R'], description: 'Go to Reports', path: '/reports' },
  { keys: ['G', 'P'], description: 'Go to Profile', path: '/profile' },
  { keys: ['?'], description: 'Show shortcuts', path: null },
];

export function KeyboardShortcuts() {
  const navigate = useNavigate();
  const [showHelp, setShowHelp] = useState(false);
  const [pending, setPending] = useState<string | null>(null);

  useEffect(() => {
    function handleKey(e: KeyboardEvent) {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;

      const key = e.key.toUpperCase();

      if (key === '?') { setShowHelp((v) => !v); return; }
      if (key === 'ESCAPE') { setShowHelp(false); setPending(null); return; }

      if (key === 'G') { setPending('G'); return; }

      if (pending === 'G') {
        const shortcut = SHORTCUTS.find((s) => s.keys[0] === 'G' && s.keys[1] === key);
        if (shortcut?.path) navigate(shortcut.path);
        setPending(null);
      }
    }

    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [navigate, pending]);

  useEffect(() => {
    if (pending) {
      const t = setTimeout(() => setPending(null), 2000);
      return () => clearTimeout(t);
    }
  }, [pending]);

  return (
    <>
      {pending && (
        <div className="fixed bottom-20 left-1/2 -translate-x-1/2 bg-gray-900 text-white text-sm px-4 py-2 rounded-lg shadow-lg z-50 font-mono">
          {pending} →
        </div>
      )}

      {showHelp && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center" onClick={() => setShowHelp(false)}>
          <div className="bg-white rounded-2xl shadow-2xl p-6 w-full max-w-md" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-bold text-lg flex items-center gap-2"><Keyboard className="w-5 h-5 text-primary-600" /> Keyboard Shortcuts</h3>
              <button onClick={() => setShowHelp(false)} className="text-gray-400 hover:text-gray-600"><X className="w-5 h-5" /></button>
            </div>
            <div className="space-y-2">
              {SHORTCUTS.map((s) => (
                <div key={s.keys.join('+')} className="flex items-center justify-between py-1.5">
                  <span className="text-sm text-gray-600">{s.description}</span>
                  <div className="flex gap-1">
                    {s.keys.map((k, i) => (
                      <span key={i} className="inline-flex items-center justify-center w-6 h-6 bg-gray-100 border border-gray-200 rounded text-xs font-bold font-mono">{k}</span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
            <p className="text-xs text-gray-400 mt-4 text-center">Press ? anywhere to toggle this panel</p>
          </div>
        </div>
      )}
    </>
  );
}
