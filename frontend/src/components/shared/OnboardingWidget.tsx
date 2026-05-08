import { useEffect, useState } from 'react';
import { CheckCircle2, Circle, ChevronDown, ChevronUp } from 'lucide-react';
import api from '@/utils/api';

interface Step { key: string; label: string; description: string; is_completed: number; }
interface OnboardingData { steps: Step[]; completed: number; total: number; progress_pct: number; is_done: boolean; }

export function OnboardingWidget() {
  const [data, setData] = useState<OnboardingData | null>(null);
  const [expanded, setExpanded] = useState(true);

  useEffect(() => {
    api.get<OnboardingData>('/onboarding').then((r) => setData(r.data)).catch(() => {});
  }, []);

  if (!data || data.is_done) return null;

  return (
    <div className="bg-gradient-to-r from-primary-50 to-blue-50 border border-primary-100 rounded-xl p-4 mb-6">
      <div className="flex items-center justify-between mb-2">
        <div>
          <p className="font-semibold text-primary-800 text-sm">Getting Started</p>
          <p className="text-xs text-primary-600">{data.completed}/{data.total} steps completed</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="w-32 h-2 bg-primary-100 rounded-full overflow-hidden">
            <div className="h-full bg-primary-500 rounded-full transition-all" style={{ width: `${data.progress_pct}%` }} />
          </div>
          <span className="text-xs font-semibold text-primary-700">{data.progress_pct}%</span>
          <button onClick={() => setExpanded(!expanded)} className="text-primary-500 hover:text-primary-700">
            {expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>
        </div>
      </div>
      {expanded && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mt-3">
          {data.steps.map((step) => (
            <div key={step.key} className={`flex items-start gap-2 p-2 rounded-lg ${step.is_completed ? 'opacity-50' : 'bg-white/60'}`}>
              {step.is_completed
                ? <CheckCircle2 className="w-4 h-4 text-green-500 flex-shrink-0 mt-0.5" />
                : <Circle className="w-4 h-4 text-primary-400 flex-shrink-0 mt-0.5" />}
              <div>
                <p className="text-xs font-medium text-gray-800">{step.label}</p>
                <p className="text-[10px] text-gray-500">{step.description}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
