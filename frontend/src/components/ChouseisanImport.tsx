import { useState } from 'react';
import { api } from '../lib/api';

export default function ChouseisanImport() {
  const [urlHash, setUrlHash] = useState('');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setMessage(null);
    try {
      await api.importChouseisan(urlHash.trim());
      setMessage({ type: 'success', text: 'インポートが完了しました' });
      setUrlHash('');
    } catch {
      setMessage({ type: 'error', text: 'インポートに失敗しました' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <section>
      <h2>調整さんインポート</h2>
      <p>調整さんの URL に含まれる <code>h=</code> 以降のハッシュ値を入力してください。</p>
      <form onSubmit={handleSubmit}>
        <div>
          <label htmlFor="url-hash">URL ハッシュ</label>
          <br />
          <input
            id="url-hash"
            type="text"
            value={urlHash}
            onChange={(e) => setUrlHash(e.target.value)}
            placeholder="例: abc123xyz"
            required
            style={{ width: '300px' }}
          />
        </div>
        <br />
        <button type="submit" disabled={loading}>
          {loading ? 'インポート中...' : 'インポート'}
        </button>
      </form>
      {message && (
        <p style={{ color: message.type === 'success' ? 'green' : 'red' }}>
          {message.text}
        </p>
      )}
    </section>
  );
}
