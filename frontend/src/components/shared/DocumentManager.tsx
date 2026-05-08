import { useEffect, useState, useRef } from 'react';
import { Upload, Download, Trash2, File, FileText, FileSpreadsheet, Image } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Spinner } from '@/components/ui/Spinner';
import { formatDateTime } from '@/utils/helpers';
import api from '@/utils/api';
import toast from 'react-hot-toast';

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

interface Doc { id: string; name: string; file_path: string; file_size: number; mime_type: string; created_at: string; }

function FileIcon({ mime }: { mime: string }) {
  if (mime.includes('pdf')) return <FileText className="w-5 h-5 text-red-500" />;
  if (mime.includes('spreadsheet') || mime.includes('excel')) return <FileSpreadsheet className="w-5 h-5 text-green-500" />;
  if (mime.includes('image')) return <Image className="w-5 h-5 text-blue-500" />;
  return <File className="w-5 h-5 text-gray-400" />;
}

export function DocumentManager({ entityType, entityId }: { entityType: string; entityId: string }) {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  async function fetchDocs() {
    const res = await api.get<{ items: Doc[] }>(`/documents?entity_type=${entityType}&entity_id=${entityId}`).finally(() => setLoading(false));
    setDocs(res.data.items);
  }
  useEffect(() => { fetchDocs(); }, [entityType, entityId]);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]; if (!file) return;
    setUploading(true);
    try {
      const form = new FormData(); form.append('file', file);
      await api.post(`/documents?entity_type=${entityType}&entity_id=${entityId}`, form, { headers: { 'Content-Type': 'multipart/form-data' } });
      toast.success('File uploaded'); fetchDocs();
    } catch { toast.error('Upload failed'); }
    finally { setUploading(false); e.target.value = ''; }
  }

  async function deleteDoc(id: string) {
    await api.delete(`/documents/${id}`); toast.success('Deleted'); fetchDocs();
  }

  function downloadDoc(doc: Doc) {
    const token = localStorage.getItem('access_token');
    fetch(`${BASE_URL}${doc.file_path}`, { headers: { Authorization: `Bearer ${token ?? ''}` } })
      .then(r => r.blob()).then(blob => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = doc.name; a.click(); });
  }

  const formatSize = (bytes: number) => bytes < 1024 * 1024 ? `${(bytes / 1024).toFixed(0)} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <p className="text-sm font-semibold text-gray-700">Documents ({docs.length})</p>
        <Button size="sm" variant="secondary" loading={uploading} onClick={() => inputRef.current?.click()}>
          <Upload className="w-3.5 h-3.5" /> Upload
        </Button>
        <input ref={inputRef} type="file" className="hidden" onChange={handleUpload} />
      </div>
      {loading ? <Spinner className="mx-auto" /> : docs.length === 0 ? (
        <p className="text-xs text-gray-400 text-center py-4">No documents attached</p>
      ) : (
        <div className="space-y-2">
          {docs.map(doc => (
            <div key={doc.id} className="flex items-center gap-3 p-2 bg-gray-50 rounded-lg">
              <FileIcon mime={doc.mime_type} />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-800 truncate">{doc.name}</p>
                <p className="text-xs text-gray-400">{formatSize(doc.file_size)} · {formatDateTime(doc.created_at)}</p>
              </div>
              <div className="flex gap-1">
                <button onClick={() => downloadDoc(doc)} className="p-1 text-gray-400 hover:text-primary-600"><Download className="w-4 h-4" /></button>
                <button onClick={() => deleteDoc(doc.id)} className="p-1 text-gray-400 hover:text-red-600"><Trash2 className="w-4 h-4" /></button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
