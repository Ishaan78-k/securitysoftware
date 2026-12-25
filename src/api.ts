import type { ActivityEvent, Examination, ModelVersion, MonitoringSession, Student, Summary } from './types';

export type ExaminationInput = {
  name: string;
  subject: string;
  examination_type: 'theory' | 'practical';
  duration_minutes: number;
  total_marks: number;
  passing_marks: number;
  instructions: string;
};

export type User = { id: string; name: string; email: string; role: 'admin' | 'teacher' | 'student' };
export type MyExam = { session_id: string; status: string; name: string; subject: string; exam_status: string; duration_minutes: number; instructions: string };

export const tokenStore = {
  get: () => sessionStorage.getItem('token'),
  set: (value: string) => sessionStorage.setItem('token', value),
  clear: () => sessionStorage.removeItem('token'),
};

export async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  if (!response.ok) {
    if (response.status === 401 && token) { tokenStore.clear(); location.reload(); }
    const detail = (await response.json().catch(() => ({}))).detail;
    throw new Error(typeof detail === 'string' ? detail : `${response.status} ${response.statusText}`);
  }
  return response.json() as Promise<T>;
}
const get = <T,>(path: string) => request<T>(path);

export const api = {
  summary: () => get<Summary>('/api/dashboard/summary'),
  activity: () => get<ActivityEvent[]>('/api/activity/recent'),
  examinations: () => get<Examination[]>('/api/examinations'),
  createExamination: (payload: ExaminationInput) => request<Examination>('/api/examinations', 'POST', payload),
  login: (email: string, password: string) => request<{ token: string; user: User }>('/api/auth/login', 'POST', { email, password }),
  me: () => get<User>('/api/auth/me'),
  createStudent: (payload: Record<string, string>) => request('/api/students', 'POST', payload),
  setStatus: (id: string, status: string) => request(`/api/examinations/${id}/status`, 'PATCH', { status }),
  assign: (id: string, class_name: string) => request<{ assigned: number }>(`/api/examinations/${id}/assignments`, 'POST', { class_name }),
  myExams: () => get<MyExam[]>('/api/my/exams'),
  start: (id: string) => request(`/api/my/sessions/${id}/start`, 'POST', { policy_acknowledged: true }),
  submit: (id: string) => request(`/api/my/sessions/${id}/submit`, 'POST'),
  students: () => get<Student[]>('/api/students'),
  monitoring: () => get<MonitoringSession[]>('/api/monitoring/sessions'),
  ml: () => get<{ models: ModelVersion[]; disclaimer: string }>('/api/ml/overview'),
  health: () => get<{ status: string; service: string; timestamp: string }>('/api/health'),
};
