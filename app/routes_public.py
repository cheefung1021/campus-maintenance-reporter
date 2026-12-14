"""Student pages (no account needed) and the health check."""
import re
import secrets

from flask import Blueprint, abort, jsonify, redirect, render_template, request, url_for

from . import config, db, log_event
from .storage import make_key, storage

bp = Blueprint("public", __name__)

TOKEN_RE = re.compile(r"^[a-f0-9]{48}$")


def detect_image_type(data):
    """Checks the file's first bytes, so a renamed file cannot pass as a photo."""
    if data[:3] == b"\xff\xd8\xff":
        return "jpg", "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png", "image/png"
    return None


def render_form(status=200, errors=None, values=None):
    return render_template(
        "report_form.html",
        title="Report a maintenance issue",
        categories=config.CATEGORIES,
        errors=errors or {},
        values=values or {},
    ), status


@bp.get("/")
def report_form():
    return render_form()


@bp.post("/reports")
def submit_report():
    values = {
        "location": request.form.get("location", "").strip(),
        "category": request.form.get("category", "").strip(),
        "description": request.form.get("description", "").strip(),
    }
    errors = {}
    if not values["location"]:
        errors["location"] = "Write where the problem is, for example Block C, level 2, Room 204."
    elif len(values["location"]) > 150:
        errors["location"] = "Keep the location under 150 characters."
    if values["category"] not in config.CATEGORIES:
        errors["category"] = "Pick what needs fixing, or choose Other."
    if not values["description"]:
        errors["description"] = "Describe the problem, for example what you see and when it started."
    elif len(values["description"]) > 2000:
        errors["description"] = "Keep the description under 2,000 characters."

    photo = request.files.get("photo")
    data = photo.read() if photo and photo.filename else b""
    image_type = None
    if not data:
        errors["photo"] = "Add a photo of the problem."
    elif len(data) > config.MAX_PHOTO_BYTES:
        errors["photo"] = "Choose a photo of 5 MB or less."
    else:
        image_type = detect_image_type(data)
        if not image_type:
            errors["photo"] = "Choose a JPEG or PNG photo."

    if errors:
        return render_form(400, errors, values)

    # Step 3 of the workflow: store the photo first, under a random key.
    extension, content_type = image_type
    photo_key = make_key(extension)
    storage.save(photo_key, data, content_type)

    # Step 4: save the report with the photo's key and a random tracking token.
    token = secrets.token_hex(24)
    cur = db.execute(
        """INSERT INTO reports (location, category, description, photo_key, tracking_token)
           VALUES (%s, %s, %s, %s, %s)""",
        (values["location"], values["category"], values["description"], photo_key, token),
    )
    log_event("report_created", report_id=cur.lastrowid, photo_key=photo_key)
    return redirect(url_for("public.submitted", token=token), code=303)


def find_by_token(token):
    if not TOKEN_RE.match(token):
        return None
    rows = db.query(
        """SELECT id, location, category, description, status, created_at, updated_at
             FROM reports WHERE tracking_token = %s""",
        (token,),
    )
    return rows[0] if rows else None


@bp.get("/submitted/<token>")
def submitted(token):
    """Confirmation page shown right after submitting, with the private tracking link."""
    report = find_by_token(token)
    if not report:
        abort(404)
    tracking_url = url_for("public.track", token=token, _external=True)
    return render_template("submitted.html", title="Report submitted", report=report, tracking_url=tracking_url)


@bp.get("/track/<token>")
def track(token):
    """Step 7: the private tracking page. Shows only the report matching the token."""
    report = find_by_token(token)
    if not report:
        abort(404)
    return render_template("track.html", title=f"Report #{report['id']}", report=report)


@bp.get("/health")
def health():
    """Health check for the load balancer: 200 only when the database answers."""
    try:
        conn = db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        finally:
            conn.close()
        return jsonify(status="ok"), 200
    except Exception:  # any database problem means this server should not get traffic
        return jsonify(status="database unavailable"), 503
