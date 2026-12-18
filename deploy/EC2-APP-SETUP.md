# Deploying the app on EC2

Written by Isaac (application). Follow these steps once, on one **build instance**. When every check passes, that instance is ready to be turned into the AMI that the launch template and Auto Scaling group use.

Region: **us-east-1** (Learner Lab). OS: **Amazon Linux 2023**. App port: **8000**. Health check: **`/health`**.

Each step lists the exact commands and what you should see. If you see something else, check [Troubleshooting](#troubleshooting) before going on.

---

## 0. Before you start

You need these from the other parts first:

| What | From | Used in |
| --- | --- | --- |
| `campus-maintenance-vpc`, with public subnet `campus-public-a` (for the build instance) and the S3 gateway endpoint on the app subnets' route table | Chee Fung (networking) | Steps 1 and 10 |
| Security group `campus-app-sg` | Yi Hern (security groups) | Step 1 |
| RDS endpoint, with `db/schema.sql` and `infra/rds-app-user.sql` already run | Yi Hern (RDS) | Step 5 |
| Password of the `campus_app` MySQL user | Yi Hern (RDS) | Step 5 |
| S3 bucket name (bucket in us-east-1) | Yi Hern (S3) | Step 5 |

The app gets its AWS access (S3) from the instance profile **LabInstanceProfile**, so no access keys go on the instance.

---

## 1. Launch the build instance

EC2 → **Launch instance**:

| Setting | Value |
| --- | --- |
| Name | `campus-app-build` |
| AMI | Amazon Linux 2023 AMI (64-bit x86) |
| Instance type | `t3.micro` (or `t2.micro`) |
| Key pair | `vockey` |
| Subnet | `campus-public-a`, **Auto-assign public IP: Enable**. The app subnets have no NAT gateway, so `dnf` and `pip` only work here. Only this build instance goes in a public subnet; the Auto Scaling instances run in `campus-app-a` and `campus-app-b` and need no internet, because everything is already installed in the AMI. |
| Security groups | `campus-app-sg`, plus a temporary group allowing **SSH (22) from My IP** only. Remove the temporary group in step 10. |
| Advanced details → IAM instance profile | `LabInstanceProfile` |
| User data | leave empty |

**Expected:** the instance is **Running** with **3/3 checks passed** (or 2/2). Connect with **EC2 Instance Connect** (or SSH as `ec2-user`).

---

## 2. Install system packages

```bash
sudo dnf update -y
sudo dnf install -y python3.11 python3.11-pip git mariadb105
python3.11 --version
```

**Expected:** `Python 3.11.x`. (`mariadb105` is only the `mysql` command-line client, for the checks in step 8.)

---

## 3. Get the code

The repository is private, so `git clone` asks for a GitHub login. Use your GitHub username and a **personal access token** (GitHub → Settings → Developer settings → Fine-grained tokens → only this repository, **Contents: Read-only**). It is not saved on the instance.

```bash
sudo git clone https://github.com/cheefung1021/campus-maintenance-reporter.git /opt/campus-reporter
ls /opt/campus-reporter
```

**Expected:** `README.md  app  db  deploy  infra  requirements.txt  run.py  scripts`

---

## 4. Create the app user and install the Python packages

The app runs as its own user `campus`, which cannot log in and cannot change the code (the code stays owned by root).

```bash
sudo useradd --system --no-create-home --shell /sbin/nologin campus
sudo python3.11 -m venv /opt/campus-reporter/.venv
sudo /opt/campus-reporter/.venv/bin/pip install --upgrade pip
sudo /opt/campus-reporter/.venv/bin/pip install -r /opt/campus-reporter/requirements.txt
sudo install -d -o campus -g campus -m 755 /var/log/campus-reporter
```

**Expected:** pip ends with `Successfully installed ... Flask-3.1.3 ... boto3-... gunicorn-...` and no errors.

---

## 5. Create the settings file (.env)

This file is only for testing on the build instance. It is **deleted before the AMI is made** (step 10), so no password or secret is stored in the machine image. Instances launched by Auto Scaling get the same file from the launch template's user data instead.

Make a long random secret first. Generate it **once** and keep it privately: the same value goes into the launch template user data in step 10, so every instance has the same one. (If instances had different secrets, staff would be signed out whenever the load balancer sends them to another instance.)

```bash
python3.11 -c "import secrets; print(secrets.token_hex(32))"
```

Then create the file:

```bash
sudo nano /opt/campus-reporter/.env
```

Paste this and replace the four `<...>` values:

```ini
PORT=8000
SECRET_KEY=<the 64-character value from above>
SECURE_COOKIES=false

DB_HOST=<RDS endpoint, e.g. campus-db.xxxxxxxx.us-east-1.rds.amazonaws.com>
DB_PORT=3306
DB_USER=campus_app
DB_PASSWORD=<campus_app password from Yi Hern>
DB_NAME=campus_reporter

STORAGE=s3
S3_BUCKET=<bucket name>
AWS_REGION=us-east-1
PRESIGN_SECONDS=900

LOGO=bubble
```

Lock it so only root and the app can read it:

```bash
sudo chown root:campus /opt/campus-reporter/.env
sudo chmod 640 /opt/campus-reporter/.env
```

| Setting | Why this value |
| --- | --- |
| `PORT=8000` | Must match the target group port |
| `SECURE_COOKIES=false` | The load balancer serves plain HTTP (no certificate in Learner Lab). Set to `true` only if HTTPS is added |
| `DB_USER=campus_app` | Least privilege: SELECT, INSERT and UPDATE only, never the RDS admin user |
| `STORAGE=s3` | Photos go to the private bucket; nothing is saved on the instance |
| `PRESIGN_SECONDS=900` | A photo link shown to staff works for 15 minutes |

**Never** commit this file or paste it in the group chat.

---

## 6. Create the staff account (once, for the whole system)

The account is saved in RDS, so this is done once, not on every instance. Choose a password of at least 8 characters.

```bash
cd /opt/campus-reporter
sudo -u campus .venv/bin/python scripts/create_staff.py staff1 '<password>'
```

**Expected:** `Staff account "staff1" is ready.`

If it says `Could not connect to MySQL`, check `DB_HOST`, the password, and that `campus-app-sg` is allowed into the RDS security group on 3306.

---

## 7. Start the app as a service

```bash
sudo cp /opt/campus-reporter/deploy/campus-reporter.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now campus-reporter
sudo systemctl status campus-reporter --no-pager
tail -n 5 /var/log/campus-reporter/app.log
```

**Expected:**
- status shows `active (running)` and `enabled`.
- the log has one line per worker like `{"event": "started", "storage": "s3", "health_check": "/health"}`.

`enable` makes the app start by itself when an instance boots from the AMI. On Auto Scaling instances, the user data in step 10 writes `.env` first and then restarts the service.

---

## 8. Check it works on the instance

**a. Health check**

```bash
curl -s -w ' %{http_code}\n' http://localhost:8000/health
```

**Expected:** `{"status":"ok"} 200`. (`503` means the app cannot reach the database.)

**b. Send a test report** (a tiny fake PNG, enough to test the upload path)

```bash
printf '\x89PNG\r\n\x1a\n' > /tmp/test.png
curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' \
  -F location='Deployment test, ignore' -F category=Other \
  -F description='Test report from the build instance' \
  -F photo=@/tmp/test.png http://localhost:8000/reports
```

**Expected:** `303 http://localhost:8000/submitted/` followed by 48 letters and numbers.

**c. The photo is in S3**

```bash
aws s3 ls s3://<bucket name>/reports/ --recursive | tail -n 1
```

**Expected:** one line ending `reports/2026/12/<random id>.png`, size `8`.

**d. The report is in RDS**

```bash
mysql -h <RDS endpoint> -u campus_app -p campus_reporter \
  -e "SELECT id, location, photo_key, status FROM reports ORDER BY id DESC LIMIT 1;"
```

**Expected:** the row `Deployment test, ignore`, the same `photo_key` as in S3, status `Open`.

**e. It logged the event**

```bash
grep report_created /var/log/campus-reporter/app.log | tail -n 1
```

**Expected:** `{"event": "report_created", "report_id": ..., "photo_key": "reports/..."}`

The test row stays in the database (the app user cannot delete). Yi Hern can remove it later with the admin user: `DELETE FROM reports WHERE location = 'Deployment test, ignore';`

---

## 9. Reboot test

Proves the app comes back by itself, which is what happens on every new Auto Scaling instance.

```bash
sudo reboot
```

Reconnect after about a minute, then:

```bash
curl -s -w ' %{http_code}\n' http://localhost:8000/health
```

**Expected:** `{"status":"ok"} 200` without starting anything by hand.

---

## 10. Hand over for the AMI

1. Yi Hern's steps install the CloudWatch agent on this same instance (it reads `/var/log/campus-reporter/app.log`). Do that before the AMI.
2. Remove the settings file and the log from the test, so no secret goes into the image:

   ```bash
   sudo systemctl stop campus-reporter
   sudo rm /opt/campus-reporter/.env
   sudo truncate -s 0 /var/log/campus-reporter/app.log
   ls -la /opt/campus-reporter/.env
   ```

   **Expected:** `No such file or directory`.
3. Remove the temporary SSH security group from the instance.
4. Create the AMI (Chee Fung): Actions → Image and templates → Create image, name `campus-app-ami-v1`. Then terminate the build instance.

**Launch template user data.** Paste this into the launch template (Advanced details → User data), with the same four values as in step 5. It runs once when each instance first boots, writes `.env`, and starts the app.

```bash
#!/bin/bash
cat > /opt/campus-reporter/.env <<'EOF'
PORT=8000
SECRET_KEY=<same 64-character value as step 5>
SECURE_COOKIES=false
DB_HOST=<RDS endpoint>
DB_PORT=3306
DB_USER=campus_app
DB_PASSWORD=<campus_app password>
DB_NAME=campus_reporter
STORAGE=s3
S3_BUCKET=<bucket name>
AWS_REGION=us-east-1
PRESIGN_SECONDS=900
LOGO=bubble
EOF
chown root:campus /opt/campus-reporter/.env
chmod 640 /opt/campus-reporter/.env
systemctl restart campus-reporter
```

Until user data has run, the service fails to start (no `.env`) and systemd keeps retrying every 3 seconds, so the instance only turns healthy once its settings are in place.

User data is not in the AMI or in Git, but anyone in the AWS account with permission to view EC2 instance attributes can read it. In a production account the password would go in Systems Manager Parameter Store or Secrets Manager instead; from the private app subnets that needs an interface VPC endpoint, which this design leaves out to keep costs down.

Values for the launch template, target group and Auto Scaling group:

| Setting | Value |
| --- | --- |
| Launch template AMI | `campus-app-ami-v1` |
| Launch template instance profile | `LabInstanceProfile` |
| Launch template security group | `campus-app-sg` |
| Launch template user data | the script above |
| Auto Scaling subnets | `campus-app-a` and `campus-app-b` (private) |
| Target group | protocol **HTTP**, port **8000**, health check path **`/health`**, success code **200** |
| Auto Scaling health check | ELB, so an instance that cannot reach the database is replaced |

The instances keep no data: reports are in RDS, photos in S3, staff logins in a signed cookie. Any instance can serve any request and can be terminated safely.

---

## 11. Final test through the load balancer

Open `http://<load balancer DNS name>/` in a browser. These results also go into the report (Section 5), so take the screenshots listed.

| # | Do this | Expected result | Screenshot |
| --- | --- | --- | --- |
| 1 | Open `/health` | `{"status":"ok"}` | yes |
| 2 | Submit a report with a real JPEG photo | "Your report is in" page with a tracking link | yes |
| 3 | Open the tracking link | Status **Open** | yes |
| 4 | Staff sign in at `/staff/login` with `staff1` | Dashboard lists the report | yes |
| 5 | Sign in with a wrong password | "Wrong username or password", no sign-in | optional |
| 6 | Open the report | Photo shows (loaded from S3 through a temporary link) | yes |
| 7 | Change status to **In Progress**, then reload the tracking page | Tracking page shows **In Progress** | yes |
| 8 | Upload a `.txt` file renamed to `.jpg` | "Choose a JPEG or PNG photo." | optional |
| 9 | S3 console → bucket → `reports/` | The photo object is there, and the bucket is not public | yes |
| 10 | CloudWatch → Log groups → `/campus-reporter/app` | `report_created` and `status_updated` events | yes |
| 11 | Target group → Targets | All instances **healthy** | yes |

---

## Updating the app later

Launch a new build instance from the latest AMI in `campus-public-a` (as in step 1), create `.env` as in step 5, then:

```bash
cd /opt/campus-reporter
sudo git pull
sudo .venv/bin/pip install -r requirements.txt
sudo systemctl restart campus-reporter
curl -s http://localhost:8000/health
```

Then repeat step 10 (delete `.env`, create a new AMI `campus-app-ami-v2`), point the launch template at it, and start an **instance refresh** on the Auto Scaling group.

---

## Troubleshooting

| What you see | Likely cause | Fix |
| --- | --- | --- |
| `/health` gives `503` | App cannot reach RDS | Check `DB_HOST` and the password in `.env`; RDS security group must allow 3306 from `campus-app-sg` |
| Service is `failed`; log says `Missing required setting` | A line is missing in `.env` | Add it, then `sudo systemctl restart campus-reporter` |
| Log says `S3_BUCKET must be set` | `STORAGE=s3` but no bucket name | Fill in `S3_BUCKET` |
| Report submit gives a 500 error page; log has `AccessDenied` or `NoCredentialsError` | Instance profile missing | Instance → Actions → Security → Modify IAM role → `LabInstanceProfile` |
| Staff photo does not load | Bucket in another region, or link expired | Bucket must be in us-east-1 and match `AWS_REGION`; reload the page for a fresh link |
| Staff keep getting signed out | Instances have different `SECRET_KEY`s | All instances must use the same launch template version (same user data) |
| New instances stay **unhealthy**; `.env` missing | User data did not run or has a typo | Check `/var/log/cloud-init-output.log` on the instance; fix the launch template and start an instance refresh |
| Photos upload on the build instance but fail on Auto Scaling instances | App subnets cannot reach S3 | The S3 gateway endpoint must be attached to the route table of `campus-app-a` and `campus-app-b` |
| Targets **unhealthy** but `curl localhost:8000/health` works | Load balancer cannot reach port 8000 | `campus-app-sg` must allow 8000 from the load balancer's security group; target group port 8000 |
| `dnf` or `pip install` hangs | Build instance has no internet | Launch it in `campus-public-a` with a public IP (the app subnets have no NAT gateway) |

To see what the app is doing: `sudo journalctl -u campus-reporter -n 50` and `tail -f /var/log/campus-reporter/app.log`.
