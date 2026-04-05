import { useState, useEffect } from 'react';
import { api } from '../lib/api';
import type { JobTable } from '../lib/types';

export default function JobTableList() {
  const [jobTables, setJobTables] = useState<JobTable[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getJobTables()
      .then(setJobTables)
      .catch(() => setError('データの取得に失敗しました'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>読み込み中...</p>;
  if (error) return <p style={{ color: 'red' }}>{error}</p>;
  if (jobTables.length === 0) return <p>仕事テーブルがありません</p>;

  return (
    <ul>
      {jobTables.map((jt) => (
        <li key={jt.id}>
          <a href={`/job-tables/${jt.id}`}>{jt.name}</a>
          <span> ({jt.start_date} 〜 {jt.end_date ?? '未設定'})</span>
        </li>
      ))}
    </ul>
  );
}
