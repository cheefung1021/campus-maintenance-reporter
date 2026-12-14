"""Reads settings from environment variables (or a .env file in the project root)."""
import os

from dotenv import load_dotenv

load_dotenv()


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required setting {name}. Copy .env.example to .env and fill it in.")
    return value


PORT = int(os.environ.get("PORT", "8000"))
SECRET_KEY = _required("SECRET_KEY")
# Set to true when the site is served over HTTPS, so the login cookie is only sent over HTTPS.
SECURE_COOKIES = os.environ.get("SECURE_COOKIES", "false").lower() == "true"

DB = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": _required("DB_USER"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "campus_reporter"),
}

STORAGE = os.environ.get("STORAGE", "local").lower()
if STORAGE not in ("local", "s3"):
    raise RuntimeError('STORAGE must be "local" or "s3".')

LOCAL_UPLOAD_DIR = os.path.abspath(os.environ.get("LOCAL_UPLOAD_DIR", "uploads"))
S3_BUCKET = os.environ.get("S3_BUCKET", "")
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
# How long a photo link shown to staff stays valid, in seconds.
PRESIGN_SECONDS = int(os.environ.get("PRESIGN_SECONDS", "900"))

MAX_PHOTO_BYTES = 5 * 1024 * 1024

CATEGORIES = ["Lighting", "Air conditioning", "Plumbing", "Electrical", "Furniture", "Cleanliness", "Other"]
STATUSES = ["Open", "In Progress", "Resolved"]

# Phosphor icon (fill style) shown for each kind of problem. https://phosphoricons.com
CATEGORY_ICONS = {
    "Lighting": "lightbulb",
    "Air conditioning": "snowflake",
    "Plumbing": "drop",
    "Electrical": "lightning",
    "Furniture": "chair",
    "Cleanliness": "broom",
    "Other": "dots-three-outline",
}

# Which logo mark to show: pin (map pin with a nut), bubble (speech bubble with a bolt) or building (building with a tick).
LOGO = os.environ.get("LOGO", "bubble").lower()
if LOGO not in ("pin", "bubble", "building"):
    LOGO = "bubble"
