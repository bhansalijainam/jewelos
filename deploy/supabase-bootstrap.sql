-- Run in the SQL Editor of a NEW, DEDICATED fictional-demo Supabase project.
-- Odoo uses public in the project's postgres DB; do not use a shared application project.
-- Disable the project's Data API first. These statements contain no credentials.
-- Create the login/password separately through the SQL Editor UI as documented.
CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA public;
-- If pg_trgm already exists in another schema, STOP and inspect the dedicated project;
-- the launcher will refuse initialization until it is available in public.

-- First create role jewelos_odoo with a unique password (see docs).
-- Then execute these grants as the project postgres administrator:
GRANT jewelos_odoo TO postgres;
GRANT CONNECT, TEMPORARY ON DATABASE postgres TO jewelos_odoo;
GRANT USAGE, CREATE ON SCHEMA public TO jewelos_odoo;
ALTER DEFAULT PRIVILEGES FOR ROLE jewelos_odoo IN SCHEMA public
    REVOKE ALL ON TABLES FROM anon, authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE jewelos_odoo IN SCHEMA public
    REVOKE ALL ON SEQUENCES FROM anon, authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE jewelos_odoo IN SCHEMA public
    REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
