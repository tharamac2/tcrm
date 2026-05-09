import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { ClipboardList } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Spinner } from '@/components/ui/Spinner';
import axios from 'axios';
import toast from 'react-hot-toast';

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';
const publicApi = axios.create({ baseURL: `${BASE_URL}/api/v1` });

interface Question { id: string; type: string; text: string; options?: string[]; }
interface SurveyInfo { id: string; title: string; description: string | null; questions: Question[]; }

export default function PublicSurveyPage() {
  const { token } = useParams<{ token: string }>();
  const [survey, setSurvey] = useState<SurveyInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitted, setSubmitted] = useState(false);
  const [notFound, setNotFound] = useState(false);
  const [answers, setAnswers] = useState<Record<string, string | number>>({});
  const [npsScore, setNpsScore] = useState<number | null>(null);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    publicApi.get<SurveyInfo>(`/surveys/public/${token}`)
      .then(r => { setSurvey(r.data); })
      .catch(() => setNotFound(true))
      .finally(() => setLoading(false));
  }, [token]);

  async function handleSubmit() {
    setSubmitting(true);
    try {
      await publicApi.post(`/surveys/public/${token}/respond`, {
        respondent_name: name || null,
        respondent_email: email || null,
        answers,
        nps_score: npsScore,
      });
      setSubmitted(true);
    } catch {
      toast.error('Failed to submit. Please try again.');
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <div className="min-h-screen flex items-center justify-center"><Spinner size="lg" /></div>;

  if (notFound) return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center"><h1 className="text-2xl font-bold text-gray-800">Survey Not Found</h1><p className="text-gray-500 mt-2">This survey is no longer active.</p></div>
    </div>
  );

  if (submitted) return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-green-50 to-emerald-50">
      <div className="text-center bg-white rounded-2xl shadow-xl p-10 max-w-md mx-4">
        <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <ClipboardList className="w-8 h-8 text-green-600" />
        </div>
        <h1 className="text-2xl font-bold text-gray-900 mb-2">Thank you!</h1>
        <p className="text-gray-500">Your feedback has been submitted successfully. We appreciate your time.</p>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-50 to-blue-50 py-10 px-4">
      <div className="max-w-xl mx-auto">
        <div className="bg-white rounded-2xl shadow-xl overflow-hidden">
          <div className="bg-purple-600 px-6 py-8 text-white">
            <ClipboardList className="w-8 h-8 mb-3 text-purple-200" />
            <h1 className="text-2xl font-bold">{survey?.title}</h1>
            {survey?.description && <p className="text-purple-200 text-sm mt-2">{survey.description}</p>}
          </div>

          <div className="p-6 space-y-6">
            {/* Respondent info */}
            <div className="grid grid-cols-2 gap-4">
              <Input label="Your Name (optional)" value={name} onChange={e => setName(e.target.value)} />
              <Input label="Email (optional)" type="email" value={email} onChange={e => setEmail(e.target.value)} />
            </div>

            {/* Questions */}
            {survey?.questions.map((q, i) => (
              <div key={q.id} className="border-t border-gray-100 pt-5">
                <p className="text-sm font-semibold text-gray-800 mb-3">
                  {i + 1}. {q.text}
                </p>

                {q.type === 'text' && (
                  <textarea
                    className="block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
                    rows={3}
                    value={String(answers[q.id] ?? '')}
                    onChange={e => setAnswers(prev => ({ ...prev, [q.id]: e.target.value }))}
                    placeholder="Type your answer..."
                  />
                )}

                {q.type === 'rating' && (
                  <div className="flex gap-2">
                    {[1, 2, 3, 4, 5].map(n => (
                      <button key={n} type="button"
                        onClick={() => setAnswers(prev => ({ ...prev, [q.id]: n }))}
                        className={`w-10 h-10 rounded-full border-2 font-semibold text-sm transition-colors ${
                          answers[q.id] === n ? 'border-purple-600 bg-purple-600 text-white' : 'border-gray-300 text-gray-600 hover:border-purple-400'
                        }`}>
                        {n}
                      </button>
                    ))}
                  </div>
                )}

                {q.type === 'multiple_choice' && q.options && (
                  <div className="space-y-2">
                    {q.options.map(opt => (
                      <label key={opt} className="flex items-center gap-3 cursor-pointer">
                        <input type="radio" name={q.id} value={opt}
                          checked={answers[q.id] === opt}
                          onChange={() => setAnswers(prev => ({ ...prev, [q.id]: opt }))}
                          className="w-4 h-4 text-purple-600" />
                        <span className="text-sm text-gray-700">{opt}</span>
                      </label>
                    ))}
                  </div>
                )}

                {q.type === 'yes_no' && (
                  <div className="flex gap-3">
                    {['Yes', 'No'].map(opt => (
                      <button key={opt} type="button"
                        onClick={() => setAnswers(prev => ({ ...prev, [q.id]: opt }))}
                        className={`px-6 py-2 rounded-lg border-2 font-medium text-sm transition-colors ${
                          answers[q.id] === opt ? 'border-purple-600 bg-purple-600 text-white' : 'border-gray-300 text-gray-600 hover:border-purple-400'
                        }`}>
                        {opt}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}

            {/* NPS Score */}
            <div className="border-t border-gray-100 pt-5">
              <p className="text-sm font-semibold text-gray-800 mb-3">
                How likely are you to recommend us? (0 = Not likely, 10 = Very likely)
              </p>
              <div className="flex gap-1 flex-wrap">
                {[0,1,2,3,4,5,6,7,8,9,10].map(n => (
                  <button key={n} type="button"
                    onClick={() => setNpsScore(n)}
                    className={`w-9 h-9 rounded-lg border-2 text-sm font-bold transition-colors ${
                      npsScore === n
                        ? n >= 9 ? 'border-green-500 bg-green-500 text-white'
                          : n >= 7 ? 'border-yellow-500 bg-yellow-500 text-white'
                          : 'border-red-500 bg-red-500 text-white'
                        : 'border-gray-200 text-gray-600 hover:border-purple-400'
                    }`}>
                    {n}
                  </button>
                ))}
              </div>
            </div>

            <Button onClick={handleSubmit} loading={submitting} className="w-full justify-center" size="lg">
              Submit Feedback
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
