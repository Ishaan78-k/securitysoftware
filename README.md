# SecureExam Monitor

SecureExam Monitor is an independent examination security platform for educational institutions. It is designed around an administrator/teacher console, a student examination client, and a separately installed Windows monitoring agent. The product uses an evidence-first model: detected activity, system-health gaps, and human-reviewed decisions remain separate.

## Current status

The current milestone includes a working React/Vite operator console and a FastAPI data API. The dashboard reads examination, student, session, agent, event, and ML model records from the database layer and renders honest empty states when no records exist. It does not generate fake statistics or random monitoring events.

Authentication, mutating examination workflows, authenticated WebSockets, the full student client, the C# Windows agent, ML training, report exports, and release hardening remain staged work. See `requirements.md`, `architecture.md`, `ml/README.md`, and `windows-agent/README.md` for the boundaries.

## Local development

Use Node.js 22+, Python 3.12+, and PostgreSQL 16+ for the intended local stack. The backend can run with SQLite when no `DATABASE_URL` is provided, which is useful for isolated API development. For the local PostgreSQL stack:

```bash
npm install
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt

docker compose -f infrastructure/docker-compose.yml up -d postgres
export DATABASE_URL=postgresql+psycopg://secureexam:secureexam_local_only@localhost:5432/secureexam
uvicorn backend.app.main:app --reload --port 8000
```

In another terminal, run `npm run dev` and open the Vite preview. The frontend proxies `/api` to `http://127.0.0.1:8000`.

## Checks

```bash
npm run typecheck
npm run build
pytest -q backend/tests
curl http://localhost:8000/api/health
```

The first backend test is read-only and verifies the health contract. Database migrations and full-stack flows must be added before production. The managed Webdev database is MySQL-compatible and shared between development and publication, so destructive or mutating verification must use an isolated test environment and a reviewed migration plan.

## Security boundaries

The browser cannot universally inspect every browser tab, cannot guarantee lockdown on an unmanaged Windows laptop, and must not silently monitor a student. The Windows agent is required for supported device-level signals and must be explicitly enrolled and session-bound. No feature may use covert persistence, arbitrary keylogging, screen recording, credential collection, security-software disabling, or anti-removal mechanisms.

ML predictions are reviewable signals only. They must include model version, anomaly score, risk category, evidence, and timestamp; they must never automatically establish cheating or determine a result.

## Folder map

- `frontend` and `src`: React/Vite dashboard.
- `backend/app`: FastAPI service and SQLAlchemy models.
- `database/migrations`: migration baseline notes; replace startup table creation with Alembic before release.
- `windows-agent`: Windows-only agent boundary and future C# project.
- `ml`: dataset, training, evaluation, and model boundaries.
- `infrastructure`: local PostgreSQL and backend container setup.
"# securitysoftware" 
