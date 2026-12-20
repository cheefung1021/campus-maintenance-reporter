"""Campus Maintenance Reporter: students report faults with a photo, staff track them to resolution."""
import json
import logging
from datetime import timedelta, timezone

from flask import Flask, render_template
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix

from . import config, db

MYT = timezone(timedelta(hours=8))  # Malaysia time, for showing dates


def log_event(event, **fields):
    """Writes one JSON line per event, easy to search in CloudWatch Logs."""
    print(json.dumps({"event": event, **fields}), flush=True)


def create_app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=config.SECRET_KEY,
        # Slightly above 5 MB so the form fields fit too; the photo itself is checked separately.
        MAX_CONTENT_LENGTH=config.MAX_PHOTO_BYTES + 512 * 1024,
        SESSION_COOKIE_NAME="cmr_session",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=config.SECURE_COOKIES,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    )
    # The AWS load balancer sits in front of the app and sets X-Forwarded-* headers.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    logging.getLogger("werkzeug").setLevel(logging.WARNING)

    app.teardown_appcontext(db.close_db)

    @app.template_filter("datetime")
    def format_datetime(value):
        if not value:
            return ""
        # The database connection uses UTC (see db.py), so convert to Malaysia time for display.
        return value.replace(tzinfo=timezone.utc).astimezone(MYT).strftime("%d %b %Y, %I:%M %p")

    from .photos import CREDIT, photo

    app.jinja_env.globals.update(photo=photo, photo_credit=CREDIT, logo=config.LOGO, category_icons=config.CATEGORY_ICONS)

    @app.template_filter("status_class")
    def status_class(status):
        return "status-" + str(status).lower().replace(" ", "-")

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"  # keeps tracking tokens out of Referer headers
        return response

    from .routes_public import bp as public_bp
    from .routes_staff import bp as staff_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(staff_bp)

    from . import i18n

    i18n.init_app(app)

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("not_found.html", title="Not found"), 404

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_e):
        from .routes_public import render_form

        return render_form(400, errors={"photo": "Choose a photo of 5 MB or less."})

    @app.errorhandler(500)
    def server_error(e):
        log_event("error", message=str(getattr(e, "original_exception", e)))
        return render_template(
            "error.html",
            title="Something went wrong",
            message="The server could not finish your request. Please try again in a moment.",
        ), 500

    log_event("started", storage=config.STORAGE, health_check="/health")
    return app
