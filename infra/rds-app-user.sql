-- Creates the app's own MySQL user on RDS, after db/schema.sql has run.
-- Run as the RDS admin user from an instance in campus-app-sg:
--   mysql -h <RDS endpoint> -u admin -p < infra/rds-app-user.sql
-- Replace APP-PASSWORD first, and never commit the real password.
-- '%' because the app connects from several instance IPs; only campus-app-sg can reach port 3306.
-- SELECT, INSERT, UPDATE only: the app never deletes, so a bug or injection cannot remove data.
CREATE USER IF NOT EXISTS 'campus_app'@'%' IDENTIFIED BY 'APP-PASSWORD';
GRANT SELECT, INSERT, UPDATE ON campus_reporter.* TO 'campus_app'@'%';
SHOW GRANTS FOR 'campus_app'@'%';
