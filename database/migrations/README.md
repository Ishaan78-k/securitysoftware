# Database migrations

The first preview milestone creates tables through SQLAlchemy metadata so the UI can be exercised immediately. Before production, replace startup table creation with Alembic migrations and record an additive baseline for the tables in `backend/app/models.py`. Never run destructive DDL against the shared managed database without an explicit review and backup/export plan.
