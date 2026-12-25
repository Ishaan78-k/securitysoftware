import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, NavLink, Route, Routes, useLocation } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bell,
  BookOpenCheck,
  ChevronRight,
  CircleHelp,
  ClipboardCheck,
  Database,
  FileBarChart,
  FileClock,
  Gauge,
  GraduationCap,
  LayoutDashboard,
  Menu,
  MonitorCheck,
  PanelLeftClose,
  PanelLeftOpen,
  Radio,
  Search,
  Settings,
  ShieldCheck,
  SlidersHorizontal,
  Users,
  X,
  Zap,
} from 'lucide-react';
import { api, type User } from './api';
import { AuthGate, StudentHome } from './auth';
import type { ActivityEvent, Examination, ModelVersion, MonitoringSession, Student, Summary } from './types';
import './styles.css';
import { LiveMonitor, QuestionButton, ExamSetup, MLPanel } from './features';

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/examinations', label: 'Examinations', icon: ClipboardCheck },
  { to: '/monitoring', label: 'Live monitoring', icon: Radio },
  { to: '/students', label: 'Students', icon: GraduationCap },
  { to: '/policies', label: 'Security policies', icon: ShieldCheck },
  { to: '/ml-analytics', label: 'ML analytics', icon: BarChart3 },
  { to: '/reports', label: 'Reports', icon: FileBarChart },
  { to: '/agents', label: 'Agent management', icon: MonitorCheck },
  { to: '/settings', label: 'Settings', icon: Settings },
];

const emptySummary: Summary = {
  total_examinations: 0,
  active_examinations: 0,
  registered_students: 0,
  connected_agents: 0,
  completed_sessions: 0,
  events_requiring_review: 0,
  agent_disconnections: 0,
  activity_trend: [],
  data_source: 'database',
};

function formatDate(value: string | null) {
  if (!value) return '—';
  return new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value));
}

function App() {
  return (
    <AuthGate>{(user, signOut) => user.role === 'student'
      ? <StudentHome user={user} signOut={signOut} />
      : <BrowserRouter><Shell user={user} signOut={signOut} /></BrowserRouter>}</AuthGate>
  );
}

function Shell({ user, signOut }: { user: User; signOut: () => void }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const current = navItems.find((item) => item.to === location.pathname) ?? navItems[0];

  useEffect(() => setMobileOpen(false), [location.pathname]);

  return (
    <div className="app-shell">
      <aside className={`sidebar ${collapsed ? 'sidebar-collapsed' : ''} ${mobileOpen ? 'sidebar-mobile-open' : ''}`}>
        <div className="brand-block">
          <div className="brand-mark"><ShieldCheck size={19} strokeWidth={2.5} /></div>
          {!collapsed && <div><div className="brand-name">SecureExam</div><div className="brand-subtitle">Monitor</div></div>}
          <button className="icon-button sidebar-close" onClick={() => setMobileOpen(false)} aria-label="Close navigation"><X size={18} /></button>
        </div>
        <div className="workspace-label">{collapsed ? 'SEC' : 'OPERATIONS WORKSPACE'}</div>
        <nav className="side-nav">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `nav-item ${isActive ? 'nav-item-active' : ''}`} title={collapsed ? label : undefined}>
              <Icon size={18} /> {!collapsed && <span>{label}</span>}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          {!collapsed && <div className="sidebar-note"><div className="sidebar-note-icon"><CircleHelp size={16} /></div><div><strong>Evidence first</strong><span>Signals are reviewable, not verdicts.</span></div></div>}
          <button className="collapse-button" onClick={() => setCollapsed((value) => !value)}>{collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />} {!collapsed && 'Collapse menu'}</button>
        </div>
      </aside>
      {mobileOpen && <button className="mobile-scrim" onClick={() => setMobileOpen(false)} aria-label="Close navigation" />}
      <main className="main-area">
        <header className="topbar">
          <button className="icon-button mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Menu size={20} /></button>
          <div className="breadcrumb"><span>SecureExam Monitor</span><ChevronRight size={15} /><strong>{current.label}</strong></div>
          <div className="topbar-actions"><div className="api-status"><span className="status-dot status-dot-muted" /> API connected</div><button className="icon-button"><Bell size={18} /></button><div className="user-chip"><div className="avatar">{user.name.slice(0, 2).toUpperCase()}</div><div className="user-meta"><strong>{user.name}</strong><span>{user.role}</span></div></div><button className="secondary-button" onClick={signOut}>Sign out</button></div>
        </header>
        <div className="content-wrap">
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/examinations" element={<ExaminationsPage />} />
            <Route path="/monitoring" element={<LiveMonitor />} />
            <Route path="/students" element={<StudentsPage />} />
            <Route path="/policies" element={<PoliciesPage />} />
            <Route path="/ml-analytics" element={<MLPanel />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/agents" element={<AgentsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Routes>
        </div>
      </main>
    </div>
  );
}

function PageIntro({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: React.ReactNode }) {
  return <div className="page-intro"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action && <div className="intro-action">{action}</div>}</div>;
}

function MetricCard({ label, value, detail, icon: Icon, tone = 'orange' }: { label: string; value: number; detail: string; icon: React.ElementType; tone?: string }) {
  return <div className="metric-card"><div className={`metric-icon metric-icon-${tone}`}><Icon size={19} /></div><div className="metric-copy"><span>{label}</span><strong>{value.toLocaleString('en-IN')}</strong><small>{detail}</small></div></div>;
}

function StatusPill({ children, tone = 'neutral' }: { children: React.ReactNode; tone?: string }) {
  return <span className={`status-pill status-${tone}`}><span className="pill-dot" />{children}</span>;
}

function EmptyState({ icon: Icon, title, body }: { icon: React.ElementType; title: string; body: string }) {
  return <div className="empty-state"><div className="empty-icon"><Icon size={22} /></div><strong>{title}</strong><span>{body}</span></div>;
}

function DataNotice() {
  return <div className="data-notice"><div className="notice-icon"><Database size={17} /></div><div><strong>Live database view</strong><span>Metrics and events come from stored records. This workspace is empty until examinations, students, agents, or events are created.</span></div></div>;
}

function DashboardPage() {
  const [summary, setSummary] = useState<Summary>(emptySummary);
  const [events, setEvents] = useState<ActivityEvent[]>([]);
  const [error, setError] = useState('');
  useEffect(() => { Promise.all([api.summary(), api.activity()]).then(([nextSummary, nextEvents]) => { setSummary(nextSummary); setEvents(nextEvents); }).catch((err) => setError(err.message)); }, []);
  return <>
    <PageIntro eyebrow="OPERATIONS OVERVIEW" title="Good evening, Operator" description="A calm view of examination readiness, connected agents, and reviewable activity." action={<button className="secondary-button"><FileClock size={16} /> View audit log</button>} />
    <DataNotice />
    {error && <div className="error-banner"><AlertTriangle size={16} /> API unavailable: {error}. Start the FastAPI service to load live records.</div>}
    <section className="metric-grid">
      <MetricCard label="Total examinations" value={summary.total_examinations} detail="All recorded exams" icon={ClipboardCheck} />
      <MetricCard label="Active examinations" value={summary.active_examinations} detail="Currently in session" icon={Zap} tone="green" />
      <MetricCard label="Registered students" value={summary.registered_students} detail="Active student records" icon={Users} tone="blue" />
      <MetricCard label="Connected agents" value={summary.connected_agents} detail="Agent status: connected" icon={MonitorCheck} tone="purple" />
    </section>
    <section className="dashboard-grid">
      <div className="panel panel-large"><div className="panel-heading"><div><span className="panel-kicker">EXAMINATION ACTIVITY</span><h2>Operational pulse</h2></div><StatusPill tone="neutral">Database-backed</StatusPill></div><div className="pulse-summary"><div><span>Completed sessions</span><strong>{summary.completed_sessions}</strong></div><div><span>Needs review</span><strong className={summary.events_requiring_review > 0 ? 'text-danger' : ''}>{summary.events_requiring_review}</strong></div><div><span>Agent disconnects</span><strong>{summary.agent_disconnections}</strong></div></div><div className="chart-wrap">{summary.activity_trend.length ? <div className="bar-chart">{summary.activity_trend.map((point) => <div className="bar-column" key={point.label}><div className="bar-value" style={{ height: `${Math.max(8, point.value * 8)}px` }} /><span>{point.label}</span></div>)}</div> : <EmptyState icon={Activity} title="No activity recorded yet" body="The activity trend will appear here after authenticated examination sessions produce events." />}</div></div>
      <div className="panel"><div className="panel-heading"><div><span className="panel-kicker">SYSTEM HEALTH</span><h2>Readiness checks</h2></div><Gauge size={20} className="panel-heading-icon" /></div><div className="health-list"><HealthRow label="Database connection" status="Available" tone="green" /><HealthRow label="Realtime event stream" status="Not configured" tone="neutral" /><HealthRow label="Windows agent fleet" status="No agents" tone="neutral" /><HealthRow label="ML model registry" status="No models" tone="neutral" /></div><div className="panel-footnote"><AlertTriangle size={14} /> System health is separate from confirmed policy violations.</div></div>
    </section>
    <section className="panel activity-panel"><div className="panel-heading"><div><span className="panel-kicker">LATEST EVIDENCE</span><h2>Recent activity</h2></div><NavLink to="/monitoring" className="text-link">Open monitoring <ChevronRight size={15} /></NavLink></div>{events.length ? <ActivityTable events={events} /> : <EmptyState icon={Activity} title="No events to review" body="USB, application, focus, heartbeat, and session events will appear here when an authorised agent reports them." />}</section>
  </>;
}

function HealthRow({ label, status, tone }: { label: string; status: string; tone: string }) { return <div className="health-row"><span><span className={`health-indicator health-${tone}`} />{label}</span><StatusPill tone={tone}>{status}</StatusPill></div>; }
function ActivityTable({ events }: { events: ActivityEvent[] }) { return <div className="table-scroll"><table><thead><tr><th>Event</th><th>Severity</th><th>Source</th><th>Occurred</th><th>Review state</th></tr></thead><tbody>{events.map((event) => <tr key={event.id}><td><strong>{event.event_type.replaceAll('_', ' ')}</strong></td><td><StatusPill tone={event.severity === 'high' ? 'danger' : event.severity === 'warning' ? 'warning' : 'neutral'}>{event.severity}</StatusPill></td><td>{event.source}</td><td>{formatDate(event.occurred_at)}</td><td>{event.review_status}</td></tr>)}</tbody></table></div>; }

function ExaminationsPage() {
  const [rows, setRows] = useState<Examination[]>([]);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState('');
  const [form, setForm] = useState({ name: '', subject: '', examination_type: 'theory' as 'theory' | 'practical', duration_minutes: 60, total_marks: 100, passing_marks: 40, instructions: '' });
  const load = () => api.examinations().then(setRows).catch(() => setRows([]));
  useEffect(() => { load(); }, []);
  const run = (work: Promise<unknown>) => work.then(load).catch((err) => alert(err.message));
  const submit = async (event: React.FormEvent) => { event.preventDefault(); setError(''); try { await api.createExamination(form); setOpen(false); setForm({ name: '', subject: '', examination_type: 'theory', duration_minutes: 60, total_marks: 100, passing_marks: 40, instructions: '' }); await load(); } catch (err) { setError(err instanceof Error ? err.message : 'Unable to create examination'); } };
  return <><PageIntro eyebrow="EXAMINATION CONTROL" title="Examinations" description="Create, schedule, activate, and review assigned theory or practical examinations." action={<button className="primary-button" onClick={() => setOpen(true)}><ClipboardCheck size={16} /> Create examination</button>} /><div className="toolbar"><div className="search-box"><Search size={16} /><input placeholder="Search examinations" /></div><button className="secondary-button"><SlidersHorizontal size={16} /> Filters</button></div><section className="panel">{rows.length ? <div className="table-scroll"><table><thead><tr><th>Name</th><th>Subject</th><th>Type</th><th>Status</th><th>Duration</th><th>Marks</th><th>Actions</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id}><td><strong>{row.name}</strong></td><td>{row.subject}</td><td>{row.type}</td><td><StatusPill tone={row.status === 'active' ? 'green' : 'neutral'}>{row.status}</StatusPill></td><td>{row.duration_minutes} min</td><td>{row.total_marks}</td><td>{row.status === 'draft' && <><QuestionButton examId={row.id} /><ExamSetup examId={row.id} /></>}{(row.status === 'draft' || row.status === 'active') && <><button className="text-button" onClick={() => { const name = prompt('Assign which class?'); if (name) run(api.assign(row.id, name).then((r) => alert(`${r.assigned} students assigned`))); }}>Assign class</button><button className="text-button" onClick={() => run(api.setStatus(row.id, row.status === 'draft' ? 'active' : 'completed'))}>{row.status === 'draft' ? 'Activate' : 'Complete'}</button></>}</td></tr>)}</tbody></table></div> : <EmptyState icon={ClipboardCheck} title="No examinations created" body="Create an examination to begin assigning students and defining a disclosed monitoring policy." />}</section>{open && <div className="modal-backdrop" onMouseDown={(event) => event.currentTarget === event.target && setOpen(false)}><form className="modal-card" onSubmit={submit}><div className="modal-heading"><div><span className="panel-kicker">NEW RECORD</span><h2>Create examination</h2></div><button type="button" className="icon-button" onClick={() => setOpen(false)}><X size={18} /></button></div><label>Examination name<input required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="e.g. Data Structures Midterm" /></label><div className="form-grid"><label>Subject<input required value={form.subject} onChange={(event) => setForm({ ...form, subject: event.target.value })} placeholder="e.g. Data Structures" /></label><label>Type<select value={form.examination_type} onChange={(event) => setForm({ ...form, examination_type: event.target.value as 'theory' | 'practical' })}><option value="theory">Theory</option><option value="practical">Practical</option></select></label><label>Duration (minutes)<input type="number" min="1" max="600" value={form.duration_minutes} onChange={(event) => setForm({ ...form, duration_minutes: Number(event.target.value) })} /></label><label>Total marks<input type="number" min="1" value={form.total_marks} onChange={(event) => setForm({ ...form, total_marks: Number(event.target.value) })} /></label><label>Passing marks<input type="number" min="0" value={form.passing_marks} onChange={(event) => setForm({ ...form, passing_marks: Number(event.target.value) })} /></label></div><label>Instructions<textarea rows={4} value={form.instructions} onChange={(event) => setForm({ ...form, instructions: event.target.value })} placeholder="Disclosed examination instructions" /></label>{error && <div className="form-error"><AlertTriangle size={15} />{error}</div>}<div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setOpen(false)}>Cancel</button><button type="submit" className="primary-button">Save as draft</button></div></form></div>}</>;
}

function StudentsPage() { const [rows, setRows] = useState<Student[]>([]); const [open, setOpen] = useState(false); const [error, setError] = useState(''); const load = () => api.students().then(setRows).catch(() => setRows([])); useEffect(() => { load(); }, []); const add = async (event: React.FormEvent<HTMLFormElement>) => { event.preventDefault(); try { await api.createStudent(Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>); setOpen(false); setError(''); await load(); } catch (err) { setError(err instanceof Error ? err.message : 'Unable to add student'); } }; return <>{open && <div className="modal-backdrop"><form className="modal-card" onSubmit={add}><h2>Add student</h2><label>Full name<input name="full_name" required minLength={2} /></label><label>Roll number<input name="roll_number" required /></label><label>Class<input name="class_name" required /></label><label>Email<input name="email" type="email" required /></label><label>Temporary password<input name="password" type="password" required minLength={8} /></label>{error && <div className="form-error">{error}</div>}<div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setOpen(false)}>Cancel</button><button className="primary-button">Save</button></div></form></div>}<PageIntro eyebrow="PEOPLE AND ASSIGNMENTS" title="Students" description="Manage verified student records and examination assignments without trusting roll numbers alone." action={<button className="primary-button" onClick={() => setOpen(true)}><Users size={16} /> Add student</button>} /><div className="toolbar"><div className="search-box"><Search size={16} /><input placeholder="Search by name or roll number" /></div><button className="secondary-button"><SlidersHorizontal size={16} /> Class filter</button></div><section className="panel">{rows.length ? <div className="table-scroll"><table><thead><tr><th>Student</th><th>Roll number</th><th>Class</th><th>Account</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id}><td><strong>{row.full_name}</strong></td><td>{row.roll_number}</td><td>{row.class_name}</td><td><StatusPill tone={row.is_active ? 'green' : 'neutral'}>{row.is_active ? 'Active' : 'Inactive'}</StatusPill></td></tr>)}</tbody></table></div> : <EmptyState icon={Users} title="No students registered" body="Student records will be loaded from the database after secure account provisioning." />}</section></>; }

function PoliciesPage() { return <><PageIntro eyebrow="DISCLOSED CONTROLS" title="Security policies" description="Define what the authorised examination session can observe and how reviewers are notified." action={<button className="primary-button"><ShieldCheck size={16} /> New policy</button>} /><div className="policy-grid"><PolicyCard title="Focus changes" description="Record when focus leaves the examination client and how long the student remains outside." state="Planned" /><PolicyCard title="USB storage" description="Record storage-device insertion and removal. Ordinary keyboards and mice are not violations." state="Planned" /><PolicyCard title="Application policy" description="Define permitted, restricted, and review-required applications without silently terminating unrelated software." state="Planned" /><PolicyCard title="Lockdown boundary" description="Use supported Windows kiosk or managed-device policies where available. A normal website cannot guarantee lockdown." state="Unsupported in browser" /></div></>; }
function PolicyCard({ title, description, state }: { title: string; description: string; state: string }) { return <div className="panel policy-card"><div className="policy-card-top"><div className="policy-icon"><SlidersHorizontal size={18} /></div><StatusPill tone={state.includes('Unsupported') ? 'warning' : 'neutral'}>{state}</StatusPill></div><h2>{title}</h2><p>{description}</p><button className="text-button">Review boundary <ChevronRight size={15} /></button></div>; }

function MLPage() { const [models, setModels] = useState<ModelVersion[]>([]); const [disclaimer, setDisclaimer] = useState('Predictions are reviewable signals and never establish cheating or determine a result automatically.'); useEffect(() => { api.ml().then((payload) => { setModels(payload.models); setDisclaimer(payload.disclaimer); }).catch(() => undefined); }, []); return <><PageIntro eyebrow="MODEL GOVERNANCE" title="ML analytics" description="Track model versions, evaluation evidence, and reviewable risk signals without overstating certainty." action={<button className="secondary-button"><BookOpenCheck size={16} /> Training guide</button>} /><div className="data-notice"><div className="notice-icon"><AlertTriangle size={17} /></div><div><strong>Human review is mandatory</strong><span>{disclaimer}</span></div></div><section className="ml-grid"><div className="panel model-panel"><div className="panel-heading"><div><span className="panel-kicker">MODEL REGISTRY</span><h2>Current versions</h2></div><Database size={20} className="panel-heading-icon" /></div>{models.length ? <div className="model-list">{models.map((model) => <div className="model-row" key={model.id}><div><strong>{model.model_type}</strong><span>{model.version}</span></div><StatusPill tone={model.status === 'ready' ? 'green' : 'neutral'}>{model.status}</StatusPill></div>)}</div> : <EmptyState icon={BarChart3} title="No trained models" body="The registry will populate after labelled data, grouped evaluation, and versioned training complete." />}</div><div className="panel"><div className="panel-heading"><div><span className="panel-kicker">EVALUATION</span><h2>Metrics</h2></div><Gauge size={20} className="panel-heading-icon" /></div><div className="metric-empty"><strong>Not available</strong><span>Precision, recall, F1, confusion matrix, and false-positive analysis require a verified model run.</span></div></div></section></>; }

function ReportsPage() { return <><PageIntro eyebrow="EXPORTS AND REVIEW" title="Reports" description="Separate detected activity from confirmed review decisions in every report." action={<button className="secondary-button"><FileBarChart size={16} /> Export center</button>} /><div className="report-grid"><ReportCard icon={ClipboardCheck} title="Examination report" text="Participants, completion, absence, results, and marks." /><ReportCard icon={Activity} title="Monitoring report" text="USB events, application events, focus changes, gaps, and teacher decisions." /><ReportCard icon={BarChart3} title="ML report" text="Model version, evaluation metrics, prediction distribution, and false-positive analysis." /></div><section className="panel report-boundary"><AlertTriangle size={18} /><div><strong>Report boundary</strong><span>Exports will label observed activity, system-health gaps, and reviewed decisions separately. A detection is not a confirmed violation.</span></div></section></>; }
function ReportCard({ icon: Icon, title, text }: { icon: React.ElementType; title: string; text: string }) { return <div className="panel report-card"><div className="report-icon"><Icon size={19} /></div><h2>{title}</h2><p>{text}</p><button className="text-button">Configure report <ChevronRight size={15} /></button></div>; }

function AgentsPage() { return <><PageIntro eyebrow="DEVICE TRUST" title="Agent management" description="Enroll, revoke, and inspect separately installed Windows monitoring agents." action={<button className="primary-button"><MonitorCheck size={16} /> Enroll agent</button>} /><div className="agent-health-banner"><div className="agent-banner-icon"><MonitorCheck size={20} /></div><div><strong>Windows agent is not connected in this preview</strong><span>Agent enrollment and heartbeat ingestion will be enabled after the C#/.NET component and authenticated event API are verified on Windows 10 and 11.</span></div></div><section className="panel"><div className="panel-heading"><div><span className="panel-kicker">FLEET INVENTORY</span><h2>Enrolled devices</h2></div><StatusPill tone="neutral">0 devices</StatusPill></div><EmptyState icon={MonitorCheck} title="No agents enrolled" body="No device is being monitored. This is an intentional empty state, not simulated fleet data." /></section></>; }

function SettingsPage() { return <><PageIntro eyebrow="WORKSPACE CONFIGURATION" title="Settings" description="Review project configuration, retention boundaries, and access controls." /><div className="settings-grid"><div className="panel setting-row"><div><strong>Authentication</strong><span>Manus OAuth session validation and role authorization are the next security milestone.</span></div><StatusPill tone="warning">Staged</StatusPill></div><div className="panel setting-row"><div><strong>Data retention</strong><span>Retention and deletion policies must be configured before production use.</span></div><StatusPill tone="neutral">Not configured</StatusPill></div><div className="panel setting-row"><div><strong>Audit logging</strong><span>Immutable raw evidence and separate review history are part of the data model boundary.</span></div><StatusPill tone="neutral">Staged</StatusPill></div></div></>; }

createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>);
