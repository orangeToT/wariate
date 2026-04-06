import { useState } from 'react';
import { api } from '../lib/api';
import type { Member } from '../lib/types';

export default function MemberImport() {
  const [nameList, setNameList] = useState('');
  const [loading, setLoading] = useState(false);
  const [imported, setImported] = useState<Member[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setImported(null);
    setError(null);
    try {
      const members = await api.importMembers(nameList.trim());
      setImported(members);
      setNameList('');
    } catch {
      setError('登録に失敗しました');
    } finally {
      setLoading(false);
    }
  };

  return (
    <section>
      <h2>メンバー一括登録</h2>
      <p>メンバー名を1行に1名ずつ入力してください。</p>
      <form onSubmit={handleSubmit}>
        <div>
          <label htmlFor="name-list">メンバー名（1行1名）</label>
          <br />
          <textarea
            id="name-list"
            value={nameList}
            onChange={(e) => setNameList(e.target.value)}
            rows={8}
            cols={30}
            placeholder={'山田 太郎\n鈴木 花子\n佐藤 次郎'}
            required
          />
        </div>
        <br />
        <button type="submit" disabled={loading}>
          {loading ? '登録中...' : '登録'}
        </button>
      </form>
      {imported && (
        <p style={{ color: 'green' }}>
          {imported.length} 名を登録しました（{imported.map((m) => m.name).join('、')}）
        </p>
      )}
      {error && <p style={{ color: 'red' }}>{error}</p>}
    </section>
  );
}
