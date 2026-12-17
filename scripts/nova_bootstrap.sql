CREATE ROLE nova_seed LOGIN
    NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS;

\password nova_seed

REVOKE CONNECT ON DATABASE nova_banking FROM PUBLIC;

GRANT CONNECT ON DATABASE nova_banking
TO nova_owner, nova_seed;

REVOKE CONNECT ON DATABASE sentinel FROM PUBLIC;

GRANT CONNECT ON DATABASE sentinel
TO sentinel_owner, sentinel_app;

SELECT
    has_database_privilege(
        'nova_seed',
        'nova_banking',
        'CONNECT'
    ) AS seed_can_connect_to_nova,

    has_database_privilege(
        'nova_seed',
        'sentinel',
        'CONNECT'
    ) AS seed_can_connect_to_sentinel,

    has_database_privilege(
        'sentinel_app',
        'nova_banking',
        'CONNECT'
    ) AS sentinel_can_connect_to_nova;

\c nova_banking 

CREATE SCHEMA IF NOT EXISTS nova
AUTHORIZATION nova_owner;

SELECT
    schema_name,
    schema_owner
FROM information_schema.schemata
WHERE schema_name = 'nova';

REVOKE ALL ON SCHEMA nova FROM PUBLIC;

GRANT USAGE ON SCHEMA nova TO nova_seed;

REVOKE CREATE ON SCHEMA nova FROM nova_seed;

\c postgres

SELECT datname
FROM pg_database
WHERE datname = 'nova_banking_test';

CREATE DATABASE nova_banking_test
OWNER nova_owner;

REVOKE CONNECT ON DATABASE nova_banking_test
FROM PUBLIC;

GRANT CONNECT ON DATABASE nova_banking_test
TO nova_owner, nova_seed;

\c nova_banking_test

CREATE SCHEMA IF NOT EXISTS nova
AUTHORIZATION nova_owner;

REVOKE ALL ON SCHEMA nova FROM PUBLIC;

GRANT USAGE ON SCHEMA nova TO nova_seed;

REVOKE CREATE ON SCHEMA nova FROM nova_seed;

