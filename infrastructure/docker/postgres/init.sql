-- PostgreSQL initialization script
-- Creates extensions and base configuration for ETL Copilot

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- Create application schema
-- Tables will be created by Alembic migrations on first start

-- Create read-only analytics role
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'etl_readonly') THEN
        CREATE ROLE etl_readonly WITH LOGIN PASSWORD 'readonly_pass';
    END IF;
END
$$;

-- Grant read-only access
GRANT CONNECT ON DATABASE etl_copilot TO etl_readonly;
GRANT USAGE ON SCHEMA public TO etl_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO etl_readonly;
