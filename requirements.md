# SecureExam Monitor — Product Requirements

## Product scope

Build an independent application named **SecureExam Monitor** for secure online theory and coding examinations on student Windows 10/11 laptops. It is not a SmartAttend module, but it uses the SmartAttend-inspired orange, charcoal, white, and slate visual system.

## Required components

1. Administrator and teacher browser dashboard.
2. Student examination client.
3. Separately installed Windows monitoring agent.
4. Shared backend, relational data model, event ingestion, realtime updates, reports, and ML pipeline.

## Non-negotiable safety constraints

- No hidden monitoring outside an authorised examination session.
- No covert screen recording, arbitrary keylogging, anti-removal persistence, credential collection, or disabling security software.
- Do not claim universal browser-tab visibility or unmanaged Windows lockdown.
- Do not treat an ML prediction as proof of cheating or use it to determine a student's result automatically.
- Do not display hardcoded production statistics or invented monitoring events.
- Unsupported behaviour must be identified explicitly.

## Functional areas

- Role-based admin, teacher, and student access.
- Examination lifecycle: draft, scheduled, active, completed, cancelled.
- Theory exams with MCQ, marking, negative marking, evaluation, and results.
- Practical exams with coding instructions, languages, test cases, and submissions.
- Student verification, assignment checks, monitoring disclosure, timer, autosave, interruption recovery, and protected submission.
- Disclosed Windows agent enrollment, heartbeat, event queue, USB storage events, permitted/restricted application policy, and focus-change events.
- Reports for examination results, monitoring activity, connectivity gaps, review decisions, and ML metrics.
- ML training and inference using Isolation Forest and teacher-labelled Random Forest models.

## Current verified milestone

The first implementation milestone provides:

- React/Vite operator console shell with stable routes for dashboard, examinations, monitoring, students, policies, ML analytics, reports, agent management, and settings.
- FastAPI endpoints for health, dashboard aggregates, recent activity, examinations, students, monitoring sessions, and ML overview.
- SQLAlchemy persistence compatible with local SQLite fallback, PostgreSQL local deployment, and the managed MySQL-compatible runtime connection.
- Empty-state behavior backed by actual database queries; no fake events or hardcoded production counts.
- Shared visual tokens and reusable status, table, metric, and navigation patterns.
- An explicit limitations panel for native Windows capabilities that are not browser-enforceable.

## Next verified stages

1. Manus OAuth session validation and backend role authorization.
2. Schema migrations and explicit setup/seed tooling.
3. Examination creation and assignment workflows.
4. Student examination client and autosave.
5. Authenticated monitoring WebSockets and event review.
6. Windows agent implementation and Windows 10/11 test matrix.
7. ML dataset, training, evaluation, versioning, and review integration.
8. Reports, export, hardening, release packaging, and complete integration tests.

## Acceptance stance

A feature is complete only after its API, UI, persistence behavior, and relevant tests are verified. The README must separate completed, partial, unsupported, security limitations, test coverage, and deployment requirements.
