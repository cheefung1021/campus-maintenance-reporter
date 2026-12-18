# AWS configuration files

Written by Chang Yi Hern. Used by the AWS configuration instructions (security groups, IAM, RDS, S3, CloudWatch, backups).

| File | Used in | What it does |
| --- | --- | --- |
| `rds-app-user.sql` | RDS setup | Creates the `campus_app` MySQL user with SELECT, INSERT and UPDATE only |
| `s3-bucket-policy.json` | S3 bucket policy | Refuses any request to the photo bucket that is not sent over HTTPS (replace BUCKET) |
| `cloudwatch-agent.json` | CloudWatch agent on the AMI | Sends `/var/log/campus-reporter/app.log` to the `/campus-reporter/app` log group, 14-day retention. Copy to `/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json` |
| `iam-least-privilege-policy.json` | Report only | The policy we would attach to our own EC2 role outside Learner Lab. Learner Lab cannot create roles, so the instances use LabRole |
