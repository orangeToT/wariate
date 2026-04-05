import type { JobTable, Member, TokenResponse } from './types';

const BASE_URL = import.meta.env.PUBLIC_API_URL ?? 'http://localhost:8000';

function getToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem('access_token');
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  if (res.status === 401) {
    localStorage.removeItem('access_token');
    window.location.href = '/login';
    throw new Error('Unauthorized');
  }

  if (!res.ok) {
    const text = await res.text();
    throw new Error(text);
  }

  return res.json() as Promise<T>;
}

export const api = {
  login: (username: string, password: string): Promise<TokenResponse> =>
    request<TokenResponse>('/api/token/', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),

  getJobTables: (): Promise<JobTable[]> =>
    request<JobTable[]>('/api/job-tables/'),

  getJobTable: (id: string): Promise<JobTable> =>
    request<JobTable>(`/api/job-tables/${id}/`),

  solveJobTable: (id: string): Promise<{ status: string }> =>
    request<{ status: string }>(`/api/job-tables/${id}/solve/`, {
      method: 'POST',
    }),

  resetAssignments: (id: string): Promise<{ status: string }> =>
    request<{ status: string }>(`/api/job-tables/${id}/assignments/reset/`, {
      method: 'POST',
    }),

  getMembers: (): Promise<Member[]> =>
    request<Member[]>('/api/members/'),

  importMembers: (nameList: string): Promise<Member[]> =>
    request<Member[]>('/api/members/import_members/', {
      method: 'POST',
      body: JSON.stringify({ name_list: nameList }),
    }),

  importChouseisan: (urlHash: string): Promise<{ status: string }> =>
    request<{ status: string }>('/api/chouseisan/import/', {
      method: 'POST',
      body: JSON.stringify({ url_hash: urlHash }),
    }),
};
