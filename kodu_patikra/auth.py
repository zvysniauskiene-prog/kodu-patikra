import os
from functools import wraps
from urllib.parse import urlparse

SESSION_USER_KEY = "google_user"


def allowed_domains():
    raw = os.getenv("GOOGLE_ALLOWED_DOMAINS", "caspian.lt")
    return {part.strip().lower().lstrip("@") for part in raw.split(",") if part.strip()}


def is_allowed_email(email: str) -> bool:
    email = (email or "").strip().lower()
    if "@" not in email:
        return False
    domain = email.rsplit("@", 1)[1]
    return domain in allowed_domains()


def oauth_configured() -> bool:
    return bool(
        os.getenv("GOOGLE_CLIENT_ID", "").strip()
        and os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
        and os.getenv("SECRET_KEY", "").strip()
    )


def safe_next_url(value: str | None, default: str = "/") -> str:
    """Allow only same-site relative redirect targets after login."""
    if not value:
        return default
    parsed = urlparse(value)
    if parsed.scheme or parsed.netloc or not value.startswith("/"):
        return default
    return value


def current_user():
    from flask import session
    return session.get(SESSION_USER_KEY)


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        from flask import redirect, request, url_for
        if not current_user():
            next_url = request.full_path if request.query_string else request.path
            return redirect(url_for("login", next=next_url))
        return view(*args, **kwargs)

    return wrapper
