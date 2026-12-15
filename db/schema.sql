-- Campus Maintenance Reporter: database setup script
-- CSC3074 Cloud Computing final project. Written by Chang Yi Hern.
--
-- Creates the campus_reporter database and its two tables:
--   staff_users  maintenance staff accounts (bcrypt password hashes only)
--   reports      one row per maintenance report; photos stay in S3 (or the local
--                uploads folder) and only the photo's object key is stored here
--
-- Run it once as an admin user:
--   Local:  mysql -u root -p < db/schema.sql
--   RDS:    mysql -h <RDS endpoint> -u admin -p < db/schema.sql
-- It is safe to run again: nothing that already exists is dropped or changed.
--
-- Column names and sizes match the app code:
--   app/routes_public.py  location <= 150 chars, description <= 2000 chars,
--                         tracking token = secrets.token_hex(24) = 48 hex chars
--   app/config.py         CATEGORIES and STATUSES lists
--   app/storage.py        photo key = reports/YYYY/MM/<uuid>.<jpg|png>
-- If any of those change in the code, change this file too.
--
-- Times: the app sets each connection to UTC (time_zone '+00:00'), so
-- created_at and updated_at are stored in UTC and the pages show Malaysia time.

CREATE DATABASE IF NOT EXISTS campus_reporter
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE campus_reporter;

CREATE TABLE IF NOT EXISTS staff_users (
  id             INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  username       VARCHAR(50)   NOT NULL,
  password_hash  VARCHAR(255)  NOT NULL COMMENT 'bcrypt hash; the plain password is never stored',
  created_at     DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_staff_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS reports (
  id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  tracking_token  CHAR(48)        NOT NULL COMMENT 'random token in the private tracking link',
  location        VARCHAR(150)    NOT NULL,
  category        ENUM('Lighting','Air conditioning','Plumbing','Electrical',
                       'Furniture','Cleanliness','Other') NOT NULL,
  description     VARCHAR(2000)   NOT NULL,
  photo_key       VARCHAR(255)    NOT NULL COMMENT 'S3 object key, reports/YYYY/MM/<uuid>.<ext>',
  status          ENUM('Open','In Progress','Resolved') NOT NULL DEFAULT 'Open',
  created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  updated_by      INT UNSIGNED    NULL COMMENT 'staff member who last changed the status; NULL until then',
  PRIMARY KEY (id),
  UNIQUE KEY uq_reports_tracking_token (tracking_token),
  UNIQUE KEY uq_reports_photo_key (photo_key),
  KEY idx_reports_status_created (status, created_at),
  KEY idx_reports_created (created_at),
  CONSTRAINT fk_reports_updated_by FOREIGN KEY (updated_by)
    REFERENCES staff_users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Next step (not in this script, so no password is saved in GitHub):
-- create the app's own MySQL user, as shown in README.md, for example
--   CREATE USER 'campus_app'@'localhost' IDENTIFIED BY '<password>';
--   GRANT SELECT, INSERT, UPDATE, DELETE ON campus_reporter.* TO 'campus_app'@'localhost';
-- On RDS use '%' instead of 'localhost', because the app connects from the EC2 instances.
