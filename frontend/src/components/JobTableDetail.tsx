import { useState, useEffect } from 'react';
import { api } from '../lib/api';
import type { JobTable, Job } from '../lib/types';

interface Props {
  id: string;
}

export default function JobTableDetail({ id }: Props) {
  const [jobTable, setJobTable] = useState<JobTable | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  async function loadJobTable() {
    setLoading(true);
    try {
      const data = await api.getJobTable(id);
      setJobTable(data);
    } catch {
      setError('データの取得に失敗しました');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadJobTable(); }, [id]);

  async function handleSolve() {
    setActionLoading(true);
    setMessage(null);
    try {
      await api.solveJobTable(id);
      setMessage('割り当てが完了しました');
      await loadJobTable();
    } catch {
      setMessage('割り当てに失敗しました');
    } finally {
      setActionLoading(false);
    }
  }

  async function handleReset() {
    setActionLoading(true);
    setMessage(null);
    try {
      await api.resetAssignments(id);
      setMessage('割り当てをリセットしました');
      await loadJobTable();
    } catch {
      setMessage('リセットに失敗しました');
    } finally {
      setActionLoading(false);
    }
  }

  if (loading) return <p>読み込み中...</p>;
  if (error || !jobTable) return <p style={{ color: 'red' }}>{error ?? 'エラー'}</p>;

  return (
    <div>
      <h2>{jobTable.name}</h2>
      <p>{jobTable.start_date} 〜 {jobTable.end_date ?? '未設定'}</p>

      <div>
        <button onClick={handleSolve} disabled={actionLoading}>割り当て実行</button>
        <button onClick={handleReset} disabled={actionLoading}>リセット</button>
      </div>
      {message && <p>{message}</p>}

      <table>
        <thead>
          <tr>
            <th>仕事名</th>
            <th>開始日時</th>
            <th>必要人数</th>
            <th>割り当て</th>
          </tr>
        </thead>
        <tbody>
          {jobTable.jobs.map((job: Job) => (
            <tr key={job.id}>
              <td>{job.name}</td>
              <td>{new Date(job.start_datetime).toLocaleString('ja-JP')}</td>
              <td>{job.required_member_count}</td>
              <td>
                {job.assignments.map((a) => a.member.name).join(', ') || '未割り当て'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
