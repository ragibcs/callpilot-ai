-- Provision non-superuser application role with NOBYPASSRLS so PostgreSQL
-- fail-closed Row-Level Security (RLS) policies are enforced at all times.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'callpilot_app') THEN
        CREATE ROLE callpilot_app LOGIN PASSWORD 'callpilot_app_change_me' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
    END IF;
END
$$;

GRANT USAGE ON SCHEMA public TO callpilot_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO callpilot_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO callpilot_app;
