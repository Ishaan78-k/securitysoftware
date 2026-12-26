import React, { useEffect, useState } from 'react';
import { request } from './api';

const fail = (e: unknown) => alert(e instanceof Error ? e.message : 'Failed');

export function QuestionButton({ examId }: { examId: string }) {
  const [open, setOpen] = useState(false);
  const add = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const d = new FormData(form);
    const options = [0, 1, 2, 3].map((i) => String(d.get(`o${i}`)));
    request(`/api/examinations/${examId}/questions`, 'POST', { text: d.get('text'), options, correct: Number(d.get('correct')), marks: Number(d.get('marks')) })
      .then(() => { form.reset(); alert('Question added'); }).catch(fail);
  };
  return <><button className="text-button" onClick={() => setOpen(true)}>Add question</button>
    {open && <div className="modal-backdrop"><form className="modal-card" onSubmit={add}>
      <label>Question<textarea name="text" required /></label>
      {[0, 1, 2, 3].map((i) => <label key={i}>Option {i + 1}<input name={`o${i}`} required /></label>)}
      <label>Correct option<select name="correct">{[0, 1, 2, 3].map((i) => <option key={i} value={i}>{i + 1}</option>)}</select></label>
      <label>Marks<input name="marks" type="number" min="1" defaultValue="1" /></label>
      <div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setOpen(false)}>Close</button><button className="primary-button">Add</button></div>
    </form></div>}</>;
}

export function ExamSetup({ examId }: { examId: string }) {
  const [mode, setMode] = useState('theory');
  useEffect(() => { request<{ mode: string }>(`/api/examinations/${examId}/rule`).then((r) => setMode(r.mode)).catch(() => undefined); }, [examId]);
  const upload = async (file?: File) => {
    if (!file) return;
    const r = await fetch(`/api/examinations/${examId}/questions/pdf`, { method: 'POST', headers: { Authorization: `Bearer ${sessionStorage.getItem('token')}` }, body: file });
    const body = await r.json().catch(() => ({}));
    alert(r.ok ? `${body.added} questions imported` : body.detail || 'Upload failed');
  };
  return <div className="btn-group">
    <select value={mode} onChange={(e) => request<{ mode: string }>(`/api/examinations/${examId}/rule`, 'POST', { mode: e.target.value }).then((r) => setMode(r.mode)).catch(fail)}>
      <option value="theory">Theory (exam page only)</option><option value="practical">Practical (VS Code allowed)</option>
    </select>
    <label className="text-button">Import PDF<input type="file" accept="application/pdf" hidden onChange={(e) => { upload(e.target.files?.[0]); e.target.value = ''; }} /></label>
  </div>;
}

type Paper = { mode: string; seconds_left: number; questions: { id: string; text: string; options: string[]; marks: number }[]; answers: Record<string, number> };

export function ExamRunner({ sid, onDone }: { sid: string; onDone: () => void }) {
  const [paper, setPaper] = useState<Paper | null>(null);
  const [left, setLeft] = useState<number | null>(null);
  const base = `/api/my/sessions/${sid}`;
  const submit = () => request(`${base}/submit`, 'POST').then(onDone).catch(fail);
  useEffect(() => {
    let practical = false;
    request<Paper>(`${base}/paper`).then((p) => { practical = p.mode === 'practical'; setPaper(p); setLeft(p.seconds_left); }).catch(fail);
    let since = 0;
    const send = (event_type: string, detail = '') => request(`${base}/events`, 'POST', { event_type, detail }).catch(() => undefined);
    const away = () => { if (!practical && !since) { since = Date.now(); send('FOCUS_LOST'); } };
    const back = () => { if (since) { send('FOCUS_RETURNED', `away ${Math.round((Date.now() - since) / 1000)}s`); since = 0; } };
    const vis = () => (document.hidden ? away() : back());
    window.addEventListener('blur', away); window.addEventListener('focus', back); document.addEventListener('visibilitychange', vis);
    const tick = setInterval(() => setLeft((v) => (v === null ? v : Math.max(0, v - 1))), 1000);
    return () => { clearInterval(tick); window.removeEventListener('blur', away); window.removeEventListener('focus', back); document.removeEventListener('visibilitychange', vis); };
  }, [sid]);
  useEffect(() => { if (left === 0) submit(); }, [left]);
  if (!paper || left === null) return <p>Loading…</p>;
  return <div>
    <strong>Monitored · {Math.floor(left / 60)}:{String(left % 60).padStart(2, '0')}</strong>
    {paper.questions.map((q, n) => <fieldset key={q.id}><legend>{n + 1}. {q.text} ({q.marks})</legend>
      {q.options.map((o, i) => <label key={i} style={{ display: 'block' }}><input type="radio" name={q.id} defaultChecked={paper.answers[q.id] === i} onChange={() => request(`${base}/answers`, 'PUT', { question_id: q.id, choice: i }).catch(fail)} /> {o}</label>)}
    </fieldset>)}
    <button className="primary-button" onClick={() => confirm('Submit this examination?') && submit()}>Submit</button>
  </div>;
}

function Timelapse({ shots, onClose }: { shots: { id: string; reason: string; at: string }[]; onClose: () => void }) {
  const [i, setI] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [src, setSrc] = useState('');
  const shot = shots[i];
  useEffect(() => {
    let url = '';
    let gone = false;
    fetch(`/api/screenshots/${shot.id}`, { headers: { Authorization: `Bearer ${sessionStorage.getItem('token')}` } })
      .then((r) => (r.ok ? r.blob() : Promise.reject()))
      .then((b) => { if (!gone) { url = URL.createObjectURL(b); setSrc(url); } })
      .catch(() => undefined);
    return () => { gone = true; if (url) setTimeout(() => URL.revokeObjectURL(url), 2000); };
  }, [shot.id]);
  useEffect(() => {
    if (!playing) return;
    if (i >= shots.length - 1) { setPlaying(false); return; }
    const t = setTimeout(() => setI(i + 1), 1000);
    return () => clearTimeout(t);
  }, [i, playing]);
  return <div className="modal-backdrop"><div className="modal-card" style={{ width: '94vw', maxWidth: 1100 }}>
    <img src={src} alt="Student screen" style={{ width: '100%', maxHeight: '65vh', objectFit: 'contain' }} />
    <p>{i + 1}/{shots.length} · {new Date(shot.at).toLocaleTimeString()} · {shot.reason}</p>
    <input type="range" min="0" max={shots.length - 1} value={i} onChange={(e) => { setPlaying(false); setI(Number(e.target.value)); }} />
    <div className="btn-group">
      <button className="text-button" onClick={() => { if (!playing && i >= shots.length - 1) setI(0); setPlaying(!playing); }}>{playing ? 'Pause' : 'Play'}</button>
      <button className="text-button" onClick={onClose}>Close</button>
    </div>
  </div></div>;
}

type Row = { id: string; name: string; roll: string; class_name: string; exam: string; status: string; agent: boolean; score: string; live: boolean; exam_status: string;
  events: { id: string; type: string; detail: string; at: string; review: string }[]; shots: { id: string; status: string; reason: string; at: string }[] };

export function LiveMonitor() {
  const [rows, setRows] = useState<Row[]>([]);
  const [find, setFind] = useState('');
  const [open, setOpen] = useState('');
  const [image, setImage] = useState('');
  const [play, setPlay] = useState<Row['shots']>([]);
  const load = () => request<Row[]>('/api/live').then(setRows).catch(() => undefined);
  useEffect(() => { load(); const t = setInterval(load, 3000); return () => clearInterval(t); }, []);
  const act = (path: string, body: unknown) => request(path, 'POST', body).then(load).catch(fail);
  const show = async (id: string) => {
    const r = await fetch(`/api/screenshots/${id}`, { headers: { Authorization: `Bearer ${sessionStorage.getItem('token')}` } });
    if (r.ok) setImage(URL.createObjectURL(await r.blob())); else alert('Not available');
  };
  const shown = rows.filter((r) => `${r.name} ${r.roll} ${r.class_name} ${r.exam}`.toLowerCase().includes(find.toLowerCase()));
  return <><h1>Live monitoring</h1><p>Alerts are observations for review, not proof of cheating.</p>
    <div className="search-box"><input placeholder="Search class, exam, roll number" value={find} onChange={(e) => setFind(e.target.value)} /></div>
    {shown.map((r) => <section className="panel" key={r.id}>
      <div className="live-head">
        <div><strong>{r.roll} · {r.name}</strong><div>{r.exam} · {r.status} {r.score}</div></div>
        <div className="btn-group">
          <span className={r.agent ? 'tag ok' : 'tag bad'}>Agent {r.agent ? 'online' : 'offline'}</span>
          <span className="tag">{r.events.filter((e) => e.review === 'unreviewed').length} unreviewed</span>
          {r.live && <span className="tag bad">Capturing</span>}
        </div>
      </div>
      <div className="btn-group">
        <button className="text-button" onClick={() => setOpen(open === r.id ? '' : r.id)}>{open === r.id ? 'Hide timeline' : 'View timeline'}</button>
        <button className="text-button" disabled={r.status !== 'active'} onClick={() => { const reason = prompt('Reason for screenshot'); if (reason) act(`/api/sessions/${r.id}/screenshots`, { reason }); }}>Take screenshot</button>
        <button className="text-button" disabled={r.status !== 'active' || r.live} onClick={() => { const reason = prompt('Reason for repeated screenshots'); if (reason) act(`/api/sessions/${r.id}/capture/start`, { reason }); }}>Start capture</button>
        <button className="text-button danger" disabled={!r.live} onClick={() => act(`/api/sessions/${r.id}/capture/stop`, {})}>Stop capture</button>
      </div>
      <div className="btn-group">
        <button className="text-button" disabled={!r.shots.some((s) => s.status === 'completed')} onClick={() => setPlay(r.shots.filter((s) => s.status === 'completed').reverse())}>Play timelapse ({r.shots.filter((s) => s.status === 'completed').length})</button>
        <button className="text-button danger" disabled={!['completed', 'cancelled'].includes(r.exam_status) || !r.shots.length} onClick={() => confirm('Permanently delete all screenshots of this student for this exam?') && request(`/api/sessions/${r.id}/screenshots`, 'DELETE').then(load).catch(fail)}>Delete screenshots</button>
      </div>
      {open === r.id && <div>
        {r.events.map((e) => <p key={e.id}>{new Date(e.at).toLocaleTimeString()} · {e.type} {e.detail} · {e.review}{' '}
          {['reviewed', 'dismissed', 'escalated'].map((status) => <button className="text-button" key={status} onClick={() => { const note = prompt('Note (optional)'); if (note !== null) act(`/api/events/${e.id}/review`, { status, note }); }}>{status}</button>)}</p>)}
        {r.shots.map((s) => <p key={s.id}>Screenshot: {s.reason} · {s.status} {s.status === 'completed' && <button className="text-button" onClick={() => show(s.id)}>View</button>}</p>)}
      </div>}
    </section>)}
    {play.length > 0 && <Timelapse shots={play} onClose={() => setPlay([])} />}
    {image && <div className="modal-backdrop" onClick={() => setImage('')}><img src={image} alt="Student screen" style={{ maxWidth: '90vw', maxHeight: '90vh' }} /></div>}
  </>;
}

type Scores = { sessions: number; needed: number; forest: string; version: string; at: string;
  rows: { student: string; score: number; unusual: boolean; risk: number | null; evidence: Record<string, number> }[] };

export function MLPanel() {
  const [data, setData] = useState<Scores | null>(null);
  const load = () => request<Scores>('/api/ml/scores').then(setData).catch(fail);
  return <><h1>ML analytics</h1><p>Scores rank sessions for review. They are not proof of cheating.</p>
    <button className="text-button" onClick={load}>Run analysis</button>
    {data && <section className="panel">
      <p>{data.sessions} submitted sessions · Isolation Forest needs {data.needed} · Random Forest: {data.forest}</p>
      <p>Model {data.version} · {new Date(data.at).toLocaleString()}</p>
      {data.rows.map((r, i) => <p key={i}><strong>{r.student}</strong> · anomaly {r.score} {r.unusual && <span className="tag bad">Unusual</span>} {r.risk !== null && `· review risk ${r.risk}`}<br />
        {Object.entries(r.evidence).map(([k, v]) => `${k.replace('_', ' ')}: ${v}`).join(' · ')}</p>)}
    </section>}
  </>;
}
