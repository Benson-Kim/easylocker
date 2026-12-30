-- Run once per database as an administrator, connected to the target database:
--   OWNER_PASSWORD=... APP_PASSWORD=... psql -X -v ON_ERROR_STOP=1 -f roles.sql <admin connection>
-- Safe to run again; it resets both passwords to the values supplied.
\getenv owner_password OWNER_PASSWORD
\getenv app_password APP_PASSWORD

SELECT format('CREATE ROLE %I', role)
FROM unnest(ARRAY['easylocker_owner', 'easylocker_app']) AS role
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = role)
\gexec

ALTER ROLE easylocker_owner LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS
    PASSWORD :'owner_password';
ALTER ROLE easylocker_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS
    PASSWORD :'app_password';

SELECT format('REVOKE ALL ON DATABASE %I FROM PUBLIC', current_database())
\gexec
SELECT format('GRANT CONNECT, CREATE, TEMPORARY ON DATABASE %I TO easylocker_owner', current_database())
\gexec
SELECT format('GRANT CONNECT ON DATABASE %I TO easylocker_app', current_database())
\gexec

ALTER SCHEMA public OWNER TO easylocker_owner;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO easylocker_app;
