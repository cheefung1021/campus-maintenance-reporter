"""Maintenance staff pages: sign in, dashboard, report detail and status updates."""
import os
import secrets
from functools import wraps

import bcrypt
from flask import Blueprint, abort, redirect, render_template, request, send_file, session, url_for

from . import config, db, log_event
from .storage import storage

bp = Blueprint("staff", __name__, url_prefix="/staff")


def staff_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("staff_id"):
            return redirect(url_for("staff.login"), code=303)
        return view(*args, **kwargs)

    return wrapper


def csrf_token():
    """Every staff form carries a token tied to the login, so another site cannot submit it."""
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(24)
    return session["csrf"]


def check_csrf():
    sent = request.form.get("_csrf", "")
    expected = session.get("csrf", "")
    if not expected or not secrets.compare_digest(sent, expected):
        abort(403)


@bp.app_context_processor
def staff_context():
    return {
        "staff_name": session.get("staff_name"),
        "csrf_token": csrf_token if session.get("staff_id") else (lambda: ""),
    }


@bp.app_errorhandler(403)
def forbidden(_e):
    return render_template(
        "error.html",
        title="Form expired",
        message="This form has expired. Go back, reload the page and try again.",
    ), 403


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if session.get("staff_id"):
            return redirect(url_for("staff.dashboard"), code=303)
        return render_template("staff/login.html", title="Staff sign in", error=None, username="")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    rows = db.query("SELECT id, username, password_hash FROM staff_users WHERE username = %s", (username,))
    user = rows[0] if rows else None
    if not user or not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        log_event("staff_login_failed", username=username)
        return render_template(
            "staff/login.html", title="Staff sign in", error="Wrong username or password.", username=username
        ), 401

    session.clear()  # start a fresh session after sign-in
    session.permanent = True
    session["staff_id"] = user["id"]
    session["staff_name"] = user["username"]
    log_event("staff_login", staff_id=user["id"])
    return redirect(url_for("staff.dashboard"), code=303)


@bp.post("/logout")
@staff_required
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for("staff.login"), code=303)


@bp.get("/")
@staff_required
def dashboard():
    """Step 5: every report, newest first, with an optional status filter."""
    status_filter = request.args.get("status")
    if status_filter not in config.STATUSES:
        status_filter = None
    sql = "SELECT id, location, category, status, created_at, updated_at FROM reports"
    params = ()
    if status_filter:
        sql += " WHERE status = %s"
        params = (status_filter,)
    reports = db.query(sql + " ORDER BY created_at DESC, id DESC", params)

    counts = {s: 0 for s in config.STATUSES}
    for row in db.query("SELECT status, COUNT(*) AS n FROM reports GROUP BY status"):
        counts[row["status"]] = row["n"]

    return render_template(
        "staff/dashboard.html",
        title="Maintenance dashboard",
        reports=reports,
        counts=counts,
        statuses=config.STATUSES,
        status_filter=status_filter,
    )


@bp.get("/reports/<int:report_id>")
@staff_required
def report_detail(report_id):
    rows = db.query(
        """SELECT r.id, r.location, r.category, r.description, r.photo_key, r.status,
                  r.created_at, r.updated_at, s.username AS updated_by_name
             FROM reports r LEFT JOIN staff_users s ON s.id = r.updated_by
            WHERE r.id = %s""",
        (report_id,),
    )
    if not rows:
        abort(404)
    report = rows[0]
    photo_url = storage.view_url(report["photo_key"]) if report["photo_key"] else None
    return render_template(
        "staff/report.html",
        title=f"Report #{report['id']}",
        report=report,
        photo_url=photo_url,
        statuses=config.STATUSES,
        saved=request.args.get("saved") == "1",
    )


@bp.post("/reports/<int:report_id>/status")
@staff_required
def update_status(report_id):
    """Step 6: change the status and record who changed it and when."""
    check_csrf()
    status = request.form.get("status")
    if status not in config.STATUSES:
        return render_template("error.html", title="Invalid status", message="Choose Open, In Progress or Resolved."), 400
    cur = db.execute(
        "UPDATE reports SET status = %s, updated_by = %s WHERE id = %s",
        (status, session["staff_id"], report_id),
    )
    if cur.rowcount == 0 and not db.query("SELECT id FROM reports WHERE id = %s", (report_id,)):
        abort(404)
    log_event("status_updated", report_id=report_id, status=status, staff_id=session["staff_id"])
    return redirect(url_for("staff.report_detail", report_id=report_id, saved=1), code=303)


@bp.get("/photos/<path:key>")
@staff_required
def photo(key):
    """Local storage only: serves photos to signed-in staff. On AWS, photos come from S3 presigned URLs."""
    path = storage.local_path(key)
    if not path or not os.path.isfile(path):
        abort(404)
    response = send_file(path)
    response.headers["Cache-Control"] = "private, no-store"
    return response
