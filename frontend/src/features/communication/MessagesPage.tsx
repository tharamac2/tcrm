import { useEffect, useState, useRef } from 'react';
import { Send, Hash } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Spinner } from '@/components/ui/Spinner';
import { Badge } from '@/components/ui/Badge';
import api from '@/utils/api';
import type { Channel, Message, PaginatedResponse } from '@/types';
import { timeAgo } from '@/utils/helpers';
import { useAuth } from '@/hooks/useAuth';
import toast from 'react-hot-toast';

export default function MessagesPage() {
  const { user } = useAuth();
  const [channels, setChannels] = useState<Channel[]>([]);
  const [selectedChannel, setSelectedChannel] = useState<Channel | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [loadingChannels, setLoadingChannels] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [compose, setCompose] = useState('');
  const [sending, setSending] = useState(false);
  const [tag, setTag] = useState('general');
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.get<PaginatedResponse<Channel>>('/channels?limit=50')
      .then((r) => {
        setChannels(r.data.items);
        if (r.data.items.length > 0) setSelectedChannel(r.data.items[0]);
      })
      .finally(() => setLoadingChannels(false));
  }, []);

  useEffect(() => {
    if (!selectedChannel) return;
    setLoadingMessages(true);
    api.get<PaginatedResponse<Message>>(`/messages?channel_id=${selectedChannel.id}&limit=50`)
      .then((r) => setMessages(r.data.items.reverse()))
      .finally(() => setLoadingMessages(false));
  }, [selectedChannel]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  async function sendMessage() {
    if (!compose.trim() || !selectedChannel) return;
    setSending(true);
    try {
      const res = await api.post<Message>('/messages', {
        channel_id: selectedChannel.id,
        content: compose,
        tag,
      });
      setMessages((prev) => [...prev, res.data]);
      setCompose('');
    } catch {
      toast.error('Failed to send message');
    } finally {
      setSending(false);
    }
  }

  const TAG_OPTIONS = ['general', 'issue', 'idea', 'announcement'];

  return (
    <div>
      <PageHeader title="Messages" subtitle="Team channels and direct messages" />

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 flex h-[calc(100vh-200px)]">
        {/* Sidebar */}
        <div className="w-56 border-r border-gray-200 flex flex-col flex-shrink-0">
          <div className="px-4 py-3 border-b border-gray-100">
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Channels</p>
          </div>
          {loadingChannels ? (
            <div className="flex justify-center py-8"><Spinner /></div>
          ) : (
            <div className="flex-1 overflow-y-auto py-2">
              {channels.map((ch) => (
                <button
                  key={ch.id}
                  onClick={() => setSelectedChannel(ch)}
                  className={`w-full flex items-center gap-2 px-4 py-2 text-sm transition-colors ${
                    selectedChannel?.id === ch.id
                      ? 'bg-primary-50 text-primary-700 font-medium'
                      : 'text-gray-600 hover:bg-gray-50'
                  }`}
                >
                  <Hash className="w-3.5 h-3.5" />
                  {ch.name}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Messages area */}
        <div className="flex-1 flex flex-col min-w-0">
          {selectedChannel ? (
            <>
              <div className="px-4 py-3 border-b border-gray-100">
                <p className="font-semibold text-gray-900">#{selectedChannel.name}</p>
                {selectedChannel.description && (
                  <p className="text-xs text-gray-400">{selectedChannel.description}</p>
                )}
              </div>

              <div className="flex-1 overflow-y-auto p-4 space-y-3">
                {loadingMessages ? (
                  <div className="flex justify-center py-8"><Spinner /></div>
                ) : messages.length === 0 ? (
                  <p className="text-sm text-gray-400 text-center py-8">No messages yet. Start the conversation!</p>
                ) : (
                  messages.map((msg) => (
                    <div key={msg.id} className={`flex gap-3 ${msg.sender_id === user?.id ? 'flex-row-reverse' : ''}`}>
                      <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-semibold text-xs flex-shrink-0">
                        {(msg.sender_name ?? '?').charAt(0)}
                      </div>
                      <div className={`max-w-[70%] ${msg.sender_id === user?.id ? 'items-end' : 'items-start'} flex flex-col gap-1`}>
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-medium text-gray-600">{msg.sender_name}</span>
                          <span className="text-xs text-gray-400">{timeAgo(msg.created_at)}</span>
                          {msg.tag !== 'general' && <Badge status={msg.tag} />}
                          {msg.requires_approval === 1 && !msg.approved_by && (
                            <span className="text-xs bg-yellow-100 text-yellow-700 px-1.5 py-0.5 rounded">pending approval</span>
                          )}
                        </div>
                        <div className={`px-3 py-2 rounded-xl text-sm ${
                          msg.sender_id === user?.id
                            ? 'bg-primary-600 text-white'
                            : 'bg-gray-100 text-gray-800'
                        }`}>
                          {msg.content}
                        </div>
                      </div>
                    </div>
                  ))
                )}
                <div ref={bottomRef} />
              </div>

              {/* Compose */}
              <div className="px-4 py-3 border-t border-gray-100">
                <div className="flex items-center gap-2 mb-2">
                  {TAG_OPTIONS.map((t) => (
                    <button
                      key={t}
                      onClick={() => setTag(t)}
                      className={`text-xs px-2 py-1 rounded-full transition-colors ${
                        tag === t ? 'bg-primary-100 text-primary-700 font-medium' : 'text-gray-500 hover:bg-gray-100'
                      }`}
                    >
                      {t}
                    </button>
                  ))}
                </div>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={compose}
                    onChange={(e) => setCompose(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && sendMessage()}
                    placeholder={`Message #${selectedChannel.name}`}
                    className="flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                  <button
                    onClick={sendMessage}
                    disabled={sending || !compose.trim()}
                    className="p-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 transition-colors"
                  >
                    <Send className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </>
          ) : (
            <div className="flex-1 flex items-center justify-center text-gray-400 text-sm">
              Select a channel to start messaging
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
