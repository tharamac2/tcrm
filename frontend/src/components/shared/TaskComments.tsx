import { useEffect, useState } from 'react';
import { Send } from 'lucide-react';
import { timeAgo } from '@/utils/helpers';

import api from '@/utils/api';
import toast from 'react-hot-toast';

interface Comment { id: string; user_id: string; content: string; author_name: string; created_at: string; }

export function TaskComments({ taskId }: { taskId: string }) {
  
  const [comments, setComments] = useState<Comment[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);

  async function fetchComments() {
    const res = await api.get<{ items: Comment[] }>(`/task-comments/${taskId}`);
    setComments(res.data.items);
  }
  useEffect(() => { fetchComments(); }, [taskId]);

  async function addComment() {
    if (!input.trim()) return;
    setSending(true);
    try {
      const mentionRegex = /@\[([^\]]+)\]\(([^)]+)\)/g;
      const mentions: string[] = [];
      let match;
      while ((match = mentionRegex.exec(input)) !== null) mentions.push(match[2]);
      await api.post(`/task-comments/${taskId}`, { content: input, mentions: mentions.length ? mentions : null });
      setInput(''); fetchComments();
    } catch { toast.error('Failed to add comment'); }
    finally { setSending(false); }
  }

  return (
    <div>
      <p className="text-sm font-semibold text-gray-700 mb-3">Comments ({comments.length})</p>
      <div className="space-y-3 mb-3 max-h-48 overflow-y-auto">
        {comments.length === 0 && <p className="text-xs text-gray-400">No comments yet</p>}
        {comments.map(c => (
          <div key={c.id} className="flex gap-2">
            <div className="w-7 h-7 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-semibold text-xs flex-shrink-0">{c.author_name.charAt(0)}</div>
            <div className="flex-1 bg-gray-50 rounded-lg px-3 py-2">
              <div className="flex items-center gap-2 mb-0.5">
                <span className="text-xs font-semibold text-gray-700">{c.author_name}</span>
                <span className="text-[10px] text-gray-400">{timeAgo(c.created_at)}</span>
              </div>
              <p className="text-xs text-gray-700">{c.content}</p>
            </div>
          </div>
        ))}
      </div>
      <div className="flex gap-2">
        <input type="text" value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && addComment()}
          placeholder="Add a comment... (use @mention to notify)" className="flex-1 text-xs border border-gray-200 rounded-lg px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-primary-500" />
        <button onClick={addComment} disabled={sending || !input.trim()} className="p-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 text-xs">
          <Send className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
}
