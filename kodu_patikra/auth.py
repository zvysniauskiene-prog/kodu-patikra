
import json, os
from functools import wraps
from flask import session, redirect, url_for, request
from werkzeug.security import check_password_hash

SESSION_KEY = "auth_user"

def users():
    raw = os.getenv("APP_USERS_JSON","").strip()
    if raw:
        try:
            value = json.loads(raw)
            if isinstance(value, dict):
                return value
        except Exception:
            pass
    u = os.getenv("APP_USERNAME","").strip()
    h = os.getenv("APP_PASSWORD_HASH","").strip()
    return {u:h} if u and h else {}

def authenticate(username, password):
    stored = users().get((username or "").strip())
    return bool(stored and check_password_hash(stored, password or ""))

def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get(SESSION_KEY):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapper
