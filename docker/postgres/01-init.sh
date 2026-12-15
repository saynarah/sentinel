#!/usr/bin/env bash
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" \
  --dbname postgres \
  -v owner_pw="$SENTINEL_MIGRATION_PASSWORD" \
  -v app_pw="$SENTINEL_DB_PASSWORD" \
  -v nova_pw="$NOVA_DB_PASSWORD" <<'SQL'

CREATE ROLE sentinel_owner LOGIN PASSWORD :'owner_pw';
CREATE ROLE sentinel_app LOGIN PASSWORD :'app_pw';
CREATE ROLE nova_owner LOGIN PASSWORD :'nova_pw';

CREATE DATABASE sentinel OWNER sentinel_owner;
CREATE DATABASE nova_banking OWNER nova_owner;

REVOKE ALL ON DATABASE sentinel FROM PUBLIC;
REVOKE ALL ON DATABASE nova_banking FROM PUBLIC;

GRANT CONNECT ON DATABASE sentinel TO sentinel_app;

\connect sentinel

CREATE SCHEMA sentinel AUTHORIZATION sentinel_owner;

REVOKE ALL ON SCHEMA public FROM PUBLIC;

GRANT USAGE ON SCHEMA sentinel TO sentinel_app;

ALTER DEFAULT PRIVILEGES FOR ROLE sentinel_owner
  IN SCHEMA sentinel
  GRANT SELECT, INSERT, UPDATE, DELETE
  ON TABLES TO sentinel_app;

SQL