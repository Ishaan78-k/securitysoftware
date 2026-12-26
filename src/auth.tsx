import React, { useEffect, useState } from 'react';
import { api, tokenStore, type MyExam, type User } from './api';
import { ExamRunner } from './features';

const message = (err: unknown) => (err instanceof Error ? err.message : 'Something went wrong');

export function AuthGate({ children }: { children: (user: User, signOut: () => void) => React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(Boolean(tokenStore.get()));
  const [error, setError] = useState('');
  useEffect(() => { if (tokenStore.get()) api.me().then(setUser).catch((e) => setError(message(e))).finally(() => setLoading(false)); }, []);
  const signOut = () => { tokenStore.clear(); setUser(null); };
  const login = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    try {
      const result = await api.login(String(data.get('email')), String(data.get('password')));
      tokenStore.set(result.token); setError(''); setUser(result.user);
    } catch (e) { setError(message(e)); }
  };
  if (loading) return null;
  if (user) return <>{children(user, signOut)}</>;
  return <div className="modal-backdrop"><form className="modal-card" onSubmit={login}>
    <h2>SecureExam sign in</h2>
    <label>Email<input name="email" type="email" required /></label>
    <label>Password<input name="password" type="password" required /></label>
    {error && <div className="form-error">{error}</div>}
    <div className="modal-actions"><button className="primary-button">Sign in</button></div>
  </form></div>;
}

export function StudentHome({ user, signOut }: { user: User; signOut: () => void }) {
  const [rows, setRows] = useState<MyExam[]>([]);
  const [agreed, setAgreed] = useState(false);
  const [error, setError] = useState('');
  const load = () => api.myExams().then(setRows).catch((e) => setError(message(e)));
  useEffect(() => { load(); }, []);
  const act = (work: Promise<unknown>) => work.then(() => { setError(''); return load(); }).catch((e) => setError(message(e)));
  return <div className="content-wrap">
    <div className="page-intro"><div><h1>My examinations</h1><p>{user.name}</p></div><button className="secondary-button" onClick={signOut}>Sign out</button></div>
    <section className="panel"><strong>Monitoring policy</strong><p>During an active examination this app records start and submission times and when you leave the exam window. If you run the SecureExam Agent, it also records USB storage and restricted apps (WhatsApp, Telegram, Discord, AnyDesk, TeamViewer, Edge, Opera, Firefox and Brave are force-closed after a 10-second warning, and unsaved work in them may be lost), and captures your screen when a teacher requests it, after showing you a notice. A teacher may also start repeated screenshots, about every 10 seconds until stopped, with a notice on screen the whole time. The agent also records the name of any app you switch to other than the exam page (and VS Code in a practical exam). A screenshot is also taken at once, with no countdown, when a tab or app switch or a USB connection is detected. Screenshots are kept until the administrator deletes them.</p>
      <label><input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} /> I have read and accept this policy</label></section>
    {error && <div className="error-banner">{error}</div>}
    {rows.length === 0 && <p>No examinations assigned.</p>}
    {rows.map((row) => <section className="panel" key={row.session_id}>
      <h2>{row.name}</h2><p>{row.subject} · {row.duration_minutes} min · {row.status.replace('_', ' ')}</p><p>{row.instructions}</p>
      {row.status === 'not_started' && row.exam_status === 'active' && <button className="primary-button" disabled={!agreed} onClick={() => act(api.start(row.session_id))}>Start</button>}
      {row.status === 'active' && row.exam_status === 'active' && <ExamRunner sid={row.session_id} onDone={load} />}
    </section>)}
  </div>;
}
