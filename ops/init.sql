\getenv apppass APP_DB_PASSWORD
\getenv readerpass METRICS_PASSWORD
CREATE ROLE pulse LOGIN PASSWORD :'apppass';
CREATE ROLE metrics LOGIN PASSWORD :'readerpass';
GRANT CREATE, USAGE ON SCHEMA public TO pulse;
CREATE SCHEMA observability AUTHORIZATION pulse;
GRANT USAGE ON SCHEMA observability TO metrics;
ALTER DEFAULT PRIVILEGES FOR ROLE pulse IN SCHEMA observability GRANT SELECT ON TABLES TO metrics;
ALTER ROLE metrics SET default_transaction_read_only = on;
