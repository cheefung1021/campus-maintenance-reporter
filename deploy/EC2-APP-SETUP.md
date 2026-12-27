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

Use **LabInstanceProfile** (LabRole) for S3, Session Manager, CloudWatch Logs and Parameter Store. The builder needs permission to save the configuration. Application instances need `ssm:GetParameter` for `/campus-reporter/env` and permission to decrypt it with the associated KMS key. Keep AWS access keys off the instances.

Before launching private instances, check the S3 gateway endpoint and the **ssm**, **ssmmessages** and **logs** interface endpoints in both private application subnets. Enable private DNS on the interface endpoints and allow TCP 443 from `campus-app-sg` to `campus-vpce-sg`. Recreate any endpoints removed during lab cleanup. See [AWS configuration files](../infra/README.md).

---

## 1. Launch the build instance

EC2 → **Launch instance**:

| Setting | Value |
| --- | --- |
| Name | `campus-app-build` |
| AMI | Amazon Linux 2023 AMI (64-bit x86) |
| Instance type | `t3.micro` (or `t2.micro`) |
| Key pair | `vockey` |
| Subnet | `campus-public-a`, **Auto-assign public IP: Enable**. The app subnets have no NAT gateway, so `dnf` and `pip` only work here. Auto Scaling instances in `campus-app-a` and `campus-app-b` use the AMI and VPC endpoints. |
| Security groups | `campus-app-sg`. Session Manager requires no inbound SSH rule. |
| Advanced details → IAM instance profile | `LabInstanceProfile` |
| User data | leave empty |

**Expected:** the instance is **Running** with **3/3 checks passed** (or 2/2). Connect with **AWS Systems Manager Session Manager**. Confirm that the SSM Agent is online and that `aws --version` works before imaging.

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

Clone the public repository over HTTPS. No GitHub credentials are required.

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

Test the settings on the builder. Step 10 saves the complete file as a SecureString in Parameter Store and removes the local copy before imaging. The launch template contains only the retrieval script.

For a new deployment, generate the Flask signing key once. Reuse the same value across all application instances so staff sessions remain valid when requests move between servers. For an existing deployment, reuse the stored configuration.

```bash
python3.11 -c "import secrets; print(secrets.token_hex(32))"
```

Then create the file:

```bash
sudo test -e /opt/campus-reporter/.env || sudo install -o root -g campus -m 0640 /dev/null /opt/campus-reporter/.env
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

## 10. Save the configuration and create the AMI

Install and enable the CloudWatch agent on the builder using [the agent configuration](../infra/cloudwatch-agent.json). Confirm it reads `/var/log/campus-reporter/app.log`.

### Save and verify the settings

On the builder, save the tested file as **one SecureString** in us-east-1. Run the first command only for a new parameter. If it already exists, skip creation and verify the existing value. Resolve any mismatch before imaging. Do not overwrite a shared parameter just to build another AMI.

```bash
sudo aws ssm put-parameter --region us-east-1 --name /campus-reporter/env \
  --type SecureString --value file:///opt/campus-reporter/.env
```

Check the decrypted value without printing it. Continue only if the comparison succeeds.

```bash
sudo /opt/campus-reporter/.venv/bin/python - <<'PY'
from pathlib import Path
import boto3

ssm = boto3.client("ssm", region_name="us-east-1")
value = ssm.get_parameter(Name="/campus-reporter/env", WithDecryption=True)["Parameter"]["Value"]
if value != Path("/opt/campus-reporter/.env").read_text():
    raise SystemExit("Configuration mismatch. Stop before imaging.")
print("Configuration verified.")
PY
```

### Prepare the image

Stop the application, remove the builder's local settings and clear the test log. Check that no secret copies, editor backups or credentials remain on the image.

```bash
sudo systemctl stop campus-reporter
sudo rm /opt/campus-reporter/.env
sudo truncate -s 0 /var/log/campus-reporter/app.log
sudo test ! -e /opt/campus-reporter/.env && echo "Local settings removed."
```

Create `campus-app-ami-v1` from the builder. Once the AMI is available, stop the builder. Select the AMI in `campus-app-lt`.

### Launch template user data

Use the following example in **Advanced details → User data**. It runs as root on first boot. A failed download stops the script before the settings are installed. Keep shell tracing disabled and never print the decrypted value.

```bash
#!/bin/bash
set -euo pipefail
umask 077
cd /opt/campus-reporter
tmp=$(mktemp .env.XXXXXX)
trap 'rm -f "$tmp"' EXIT
aws ssm get-parameter --region us-east-1 --name /campus-reporter/env \
  --with-decryption --query Parameter.Value --output text > "$tmp"
test -s "$tmp"
chown root:campus "$tmp"
chmod 0640 "$tmp"
mv -f "$tmp" .env
systemctl restart campus-reporter
systemctl enable --now amazon-cloudwatch-agent
```

On a new private instance, use Session Manager to check `sudo cloud-init status`, `sudo ls -l /opt/campus-reporter/.env` and `systemctl is-active campus-reporter amazon-cloudwatch-agent`. Expect cloud-init to finish, the file to have mode `0640` and owner `root:campus`, and both services to be active. Repeat the local health check in step 8a before testing through the load balancer.

Values for the launch template, target group and Auto Scaling group:

| Setting | Value |
| --- | --- |
| Launch template AMI | `campus-app-ami-v1` |
| Launch template instance profile | `LabInstanceProfile` |
| Launch template security group | `campus-app-sg` |
| Launch template user data | the script above |
| Auto Scaling subnets | `campus-app-a` and `campus-app-b` (private) |
| Target group | protocol **HTTP**, port **8000**, health check path **`/health`**, success code **200** |
| Auto Scaling health checks | EC2 and ELB, 300-second grace period |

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

Launch a new build instance from the latest AMI in `campus-public-a` (as in step 1), restore the existing settings using the retrieval script in step 10, then:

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
| Staff keep getting signed out | Instances have different `SECRET_KEY`s | Check that every instance loaded the same signing key from Parameter Store without displaying it |
| New instances stay **unhealthy**; `.env` missing | Configuration retrieval failed | Check cloud-init status, the SSM endpoint and private DNS, TCP 443, the parameter name and the instance profile permissions |
| Photos upload on the build instance but fail on Auto Scaling instances | App subnets cannot reach S3 | The S3 gateway endpoint must be attached to the route table of `campus-app-a` and `campus-app-b` |
| Targets **unhealthy** but `curl localhost:8000/health` works | Load balancer cannot reach port 8000 | `campus-app-sg` must allow 8000 from the load balancer's security group; target group port 8000 |
| `dnf` or `pip install` hangs | Build instance has no internet | Launch it in `campus-public-a` with a public IP (the app subnets have no NAT gateway) |

To see what the app is doing: `sudo journalctl -u campus-reporter -n 50` and `tail -f /var/log/campus-reporter/app.log`.
