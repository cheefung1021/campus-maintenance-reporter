"""Photo storage. Two drivers with the same functions:
  local - saves photos in a folder on this computer (for the local demo)
  s3    - saves photos in a private S3 bucket and shows them through presigned URLs (for AWS)
"""
import os
import uuid
from datetime import datetime, timezone

from flask import url_for

from . import config


def make_key(extension):
    """Builds the object key, for example reports/2026/12/3f9c...e1.jpg"""
    now = datetime.now(timezone.utc)
    return f"reports/{now:%Y}/{now:%m}/{uuid.uuid4()}.{extension}"


class LocalStorage:
    def save(self, key, data, content_type):
        path = self.local_path(key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)

    def view_url(self, key):
        # Staff pages load the photo through an app route that checks the staff login.
        return url_for("staff.photo", key=key)

    def local_path(self, key):
        root = config.LOCAL_UPLOAD_DIR
        path = os.path.abspath(os.path.join(root, key))
        if not path.startswith(root + os.sep):
            return None  # blocks ../ tricks
        return path


class S3Storage:
    def __init__(self):
        import boto3
        from botocore.config import Config

        if not config.S3_BUCKET:
            raise RuntimeError("S3_BUCKET must be set when STORAGE=s3.")
        # No access keys here: on EC2, boto3 uses the instance profile (LabInstanceProfile in Learner Lab).
        self.client = boto3.client(
            "s3", region_name=config.AWS_REGION, config=Config(signature_version="s3v4")
        )

    def save(self, key, data, content_type):
        self.client.put_object(Bucket=config.S3_BUCKET, Key=key, Body=data, ContentType=content_type)

    def view_url(self, key):
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": config.S3_BUCKET, "Key": key},
            ExpiresIn=config.PRESIGN_SECONDS,
        )

    def local_path(self, key):
        return None


storage = S3Storage() if config.STORAGE == "s3" else LocalStorage()
