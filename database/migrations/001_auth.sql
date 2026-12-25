-- Only for a database created before this change.
ALTER TABLE users ADD COLUMN password_hash VARCHAR(255);
ALTER TABLE examination_sessions ADD COLUMN policy_acknowledged_at TIMESTAMP WITH TIME ZONE;
