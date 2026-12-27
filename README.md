# Campus Maintenance Reporter

CSC3074 Cloud Computing final project. Students report a campus fault (location, category, description and a photo) without an account and get a private link to track its status. Maintenance staff sign in to a dashboard, view every report and its photo, and move it from **Open** to **In Progress** to **Resolved**.

Built with Python 3 and Flask. Report data is stored in MySQL (Amazon RDS on AWS). Photos are stored in a local folder for the demo, or in a private S3 bucket on AWS.

| Setting | Value |
| --- | --- |
| Port | **8000** by default (change with `PORT` in `.env`) |
| Health-check path | **`/health`**: returns 200 `{"status": "ok"}` when the database is reachable, 503 when it is not |
| Student pages | `/` (report form), `/track/<token>` (private tracking page) |
| Staff pages | `/staff/login`, `/staff/` (dashboard) |

## Run it locally

You need **Python 3.10 or newer** and **MySQL 8** (or MariaDB) running on your computer.

1. **Get the code and install the packages**

   ```bash
   git clone https://github.com/cheefung1021/campus-maintenance-reporter.git
   cd campus-maintenance-reporter
   python -m venv .venv
   # Windows:      .venv\Scripts\activate
   # macOS/Linux:  source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Create the database.** Run the setup script `db/schema.sql` (written and pushed by Yi Hern), then create a MySQL user for the app:

   ```bash
   mysql -u root -p < db/schema.sql
   ```

   ```sql
   CREATE USER 'campus_app'@'localhost' IDENTIFIED BY 'choose-a-password';
   GRANT SELECT, INSERT, UPDATE ON campus_reporter.* TO 'campus_app'@'localhost';
   ```

3. **Add your settings.** Copy `.env.example` to `.env`, then set `DB_PASSWORD` to the password above and `SECRET_KEY` to a random value:

   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

4. **Create a staff account**

   ```bash
   python scripts/create_staff.py staff1 YourPassword123
   ```

5. **Start the app**

   ```bash
   python run.py
   ```

   Open <http://localhost:8000>. Staff sign in at <http://localhost:8000/staff/login>.

## Application Testing Procedure

1. On the home page, submit a report with a JPEG or PNG photo. Copy the tracking link from the confirmation page.
2. Sign in as staff, open the report, check the photo shows, and change the status from **Open** to **In Progress**.
3. Reopen the student's tracking link. It should show **In Progress**.
4. Optional check in MySQL:

   ```sql
   SELECT id, location, photo_key, status, updated_by, updated_at FROM campus_reporter.reports;
   ```

## Settings (`.env`)

| Name | Purpose |
| --- | --- |
| `PORT` | Port to listen on (default 8000) |
| `SECRET_KEY` | Signs the staff login cookie. **Use the same value on every EC2 instance**, or staff are signed out when the load balancer switches servers |
| `SECURE_COOKIES` | `true` only when the site is served over HTTPS |
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | MySQL connection (the RDS endpoint on AWS) |
| `STORAGE` | `local` (saves photos in `LOCAL_UPLOAD_DIR`) or `s3` |
| `S3_BUCKET`, `AWS_REGION` | Needed when `STORAGE=s3` |
| `PRESIGN_SECONDS` | How long staff photo links last (default 900 = 15 minutes) |
| `LOGO` | Logo mark: `bubble` (default), `pin` or `building` |

## Running on AWS (EC2)
See the [EC2 deployment guide](deploy/EC2-APP-SETUP.md) and [AWS configuration files](infra/README.md). The repository is public, so cloning over HTTPS requires no GitHub sign-in.

The builder supplies the application and dependencies in a custom AMI. At first boot, each private EC2 instance retrieves the encrypted `/campus-reporter/env` SecureString from AWS Systems Manager Parameter Store and writes a restricted `.env` file. Keep passwords and the Flask signing key out of Git, the AMI and launch template user data.

- Set `STORAGE=s3`, `S3_BUCKET=<bucket name>`, `AWS_REGION=us-east-1` and `DB_HOST=<RDS endpoint>`. Do **not** put AWS access keys in `.env`. The app uses the EC2 instance profile (LabInstanceProfile in Learner Lab), which needs `s3:PutObject` and `s3:GetObject` on the bucket.
- Use a production server instead of `python run.py`:

  ```bash
  gunicorn --workers 2 --bind 0.0.0.0:8000 "app:create_app()"
  ```

- **Load balancer target group:** HTTP on the same port as the app (8000 unless changed), health-check path `/health`, success code `200`.
- **Security group for the instances:** allow the app port only from the load balancer's security group.
- The instances keep no data. Reports are in RDS, photos are in S3, and staff logins are in a signed cookie, so any instance can serve any request and one can be terminated without losing anything.
- The app prints one JSON line per event (`report_created`, `status_updated`, `staff_login`, `staff_login_failed`, `error`), which the CloudWatch agent can ship to CloudWatch Logs.

## Design

The pages follow two design skills: [Taste Skill](https://www.tasteskill.dev/) (design-taste-frontend 2.5) for the system, and the craft rules of [Stageshow](https://github.com/benjitaylor/skills) for spacing, icons and colour.

- **Palette** white-mint-tiles: white ground, near-black ink (`#232323`), one grey surface. Mint (`#a1ffcb`) fills only a few whole tiles (the "what happens next" tile, the tracking-link panel, the "status saved" notice). Status colours mean status only: red Open, amber In Progress, green Resolved.
- **Type** Funnel Display for headings, Funnel Sans for text, from Google Fonts. Body 16px, nothing under 13px.
- **Icons** one family, [Phosphor](https://phosphoricons.com) fill style, loaded from a CDN, one colour each.
- **Logo** a custom mark in three options (`app/templates/_mark.html`, `app/static/logo/`): `pin` (map pin with a nut), `bubble` (speech bubble with a bolt), `building` (building with a tick). Choose with `LOGO=` in `.env`; default `bubble`.
- **Photos** real Sunway campus photos around the report form and the staff sign-in page, never in the dashboard. Put your own photos in `app/static/img/` with the file names in `app/photos.py` and they replace the Wikimedia Commons copies. The footer carries the credit line.
- **Rules kept** labels above 48px fields, each error under its field, 44px tap targets, visible keyboard focus, one filled button per view, one entrance animation on the home page only, reduced motion respected.

## Project layout

```
app/
  __init__.py         app setup, date formatting, security headers, error pages
  config.py           reads .env
  db.py               MySQL connection and query helpers
  storage.py          photo storage: local folder or S3 with presigned URLs
  photos.py           campus photos for the student pages, and their credit line
  routes_public.py    report form, confirmation page, tracking page, /health
  routes_staff.py     staff login, dashboard, report page, status updates
  templates/          HTML pages
  static/             style.css, app.js (error focus, photo picker, copy link), logo/, img/
db/schema.sql         database setup script (owned and pushed by Yi Hern)
scripts/create_staff.py
run.py                local start
```
