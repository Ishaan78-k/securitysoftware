# SecureExam Monitor — Architecture and Design

## Product position

SecureExam Monitor is a standalone examination security platform for educational institutions. It combines examination management, a student examination client, disclosed monitoring sessions, reviewable activity evidence, and ML-assisted triage without treating an anomaly prediction as proof of cheating.

## System architecture

- **Frontend:** React + TypeScript + Vite, React Router, Tailwind-compatible design tokens, Lucide icons, Recharts.
- **Backend:** Python FastAPI with SQLAlchemy and Pydantic. The connection layer accepts PostgreSQL for local deployment, the Manus-managed MySQL-compatible connection in Cloud, or SQLite for an isolated development fallback.
- **Persistence:** Relational records for users, examinations, assignments, sessions, monitoring agents, activity events, reviews, and model versions. Event metadata is JSON and raw evidence is immutable.
- **Realtime:** WebSocket endpoint will publish authenticated examination-session events. The initial milestone exposes read-only HTTP aggregates and keeps the WebSocket contract documented.
- **Windows agent:** Separate C#/.NET application. Windows-only device and focus APIs are not simulated in the browser. The agent must operate only during an authorised, disclosed session.
- **ML:** Separate Python pipeline using pandas, NumPy, scikit-learn and joblib. Isolation Forest is for unusual-session triage; Random Forest is trained only from teacher-reviewed labels.

## Design direction

Three candidate directions were considered: **Audit Console** (0.05): restrained enterprise monitoring with evidence-first tables; **Signal Room** (0.03): darker command-centre UI with dense realtime telemetry; **Calm Compliance** (0.07): lighter institutional SaaS with prominent disclosure and review states. **Chosen direction: Audit Console.**

### Design Movement

Evidence-first enterprise SaaS: a calm operational console inspired by modern compliance and observability products, not a gaming dashboard or decorative admin template.

### Core Principles

1. Make the current examination state legible in seconds.
2. Distinguish detected activity, system health, and reviewed decisions.
3. Prefer clean surfaces, strong alignment, and restrained status color.
4. Keep actions explicit, reversible, and permission-aware.

### Color Philosophy

SmartAttend orange `#F97316` is the signature action color: warm enough to feel human and educational, but reserved for primary actions and active signals. Dark charcoal `#1E1E2E` anchors navigation and high-trust surfaces. White cards and slate text keep evidence readable. Green, amber, and red are reserved for system health and review semantics rather than decoration.

### Layout Paradigm

A persistent left rail anchors the operator's mental model while the content canvas uses an asymmetric command row: one large operational summary, two compact health panels, and evidence tables below. Pages should feel like a sequence of review surfaces rather than a generic centered card grid.

### Signature Elements

- Orange vertical active-rail marker and compact status dot language.
- “Review state” chips that always distinguish `Detected`, `Healthy`, `Review required`, and `Reviewed`.
- Evidence tables with time, source, event type, and reviewer outcome kept in stable columns.

### Interaction Philosophy

Every monitoring or ML result is presented as an observation with evidence, timestamp, model version where relevant, and a review path. Destructive or high-impact actions require an explicit confirmation step. Unsupported browser-only guarantees are shown as limitations, not hidden behind a successful-looking toggle.

### Animation

Use short 150–220ms opacity and translate transitions for page changes, hover states, and status refreshes. Avoid looping motion in monitoring views; realtime changes should use a restrained highlight pulse on the changed row only.

### Typography System

Use Inter with a 24–28px page title, 18–20px section title, 15–16px card title, 14px body, and 12–13px supporting text. Numbers use tabular alignment where possible. Headings should be direct and operational: “Live monitoring”, “Events requiring review”, “Agent health”.

### Brand Essence

A defensible examination operations layer for institutions that need secure workflows without pretending that imperfect signals are certainty. Personality: **precise, transparent, composed**.

### Brand Voice

Use plain, accountable language. Example lines: “Detected activity is not a confirmed violation.” and “Review the evidence before deciding.” Avoid fear-based copy or claims of perfect accuracy.

### Wordmark & Logo

Use a compact shield-and-check motif beside the SecureExam Monitor wordmark. The shield represents the authorised exam boundary; the check is a review decision, not an automatic verdict.

### Signature Brand Color

`#F97316` — SecureExam Orange.

## Current milestone

Stage 1 and the first Stage 2 surface implement the shared design system, data-backed dashboard aggregates, navigation for the main operator surfaces, and a FastAPI endpoint contract. Authentication, mutating exam workflows, WebSockets, the Windows agent, and ML training are documented as subsequent verified stages rather than faked in the UI.
