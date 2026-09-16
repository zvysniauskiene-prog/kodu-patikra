import json
import os
import secrets

from authlib.integrations.flask_client import OAuth
from flask import Flask, jsonify, redirect, render_template, request, session, url_for

from kodu_patikra.auth import (
    SESSION_USER_KEY,
    current_user,
    is_allowed_email,
    login_required,
    oauth_configured,
    safe_next_url,
)
from kodu_patikra.document_parser import normalize_code, parse_document
from kodu_patikra.engine import check_code

try:
    from kodu_patikra.config import CACHE_DIR
    from kodu_patikra.legal_sources import refresh_metadata
except Exception:
    refresh_metadata = None
    CACHE_DIR = None

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", secrets.token_hex(32))
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("FLASK_ENV", "production") != "development"

# Render terminates TLS before forwarding traffic to Gunicorn. Respect the original scheme
# so OAuth callback URLs are generated with https:// in production.
try:
    from werkzeug.middleware.proxy_fix import ProxyFix

    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
except Exception:
    pass

oauth = OAuth(app)
if oauth_configured():
    oauth.register(
        name="google",
        client_id=os.getenv("GOOGLE_CLIENT_ID"),
        client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/login")
def login():
    if current_user():
        return redirect(url_for("index"))
    return render_template(
        "login.html",
        oauth_ready=oauth_configured(),
        allowed_domains=sorted(os.getenv("GOOGLE_ALLOWED_DOMAINS", "caspian.lt").split(",")),
    )


@app.get("/auth/google")
def google_login():
    if not oauth_configured():
        return render_template(
            "login.html",
            oauth_ready=False,
            error="Google prisijungimas dar nesukonfigūruotas Render aplinkoje.",
            allowed_domains=sorted(os.getenv("GOOGLE_ALLOWED_DOMAINS", "caspian.lt").split(",")),
        ), 503

    session["login_next"] = safe_next_url(request.args.get("next"))
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI", "").strip() or url_for("google_callback", _external=True)
    return oauth.google.authorize_redirect(redirect_uri)


@app.get("/auth/google/callback")
def google_callback():
    if not oauth_configured():
        return redirect(url_for("login"))

    try:
        token = oauth.google.authorize_access_token()
        userinfo = token.get("userinfo")
        if not userinfo:
            userinfo = oauth.google.userinfo(token=token)
    except Exception:
        session.clear()
        return render_template(
            "login.html",
            oauth_ready=True,
            error="Nepavyko patvirtinti Google prisijungimo. Bandykite dar kartą.",
            allowed_domains=sorted(os.getenv("GOOGLE_ALLOWED_DOMAINS", "caspian.lt").split(",")),
        ), 401

    email = (userinfo.get("email") or "").strip().lower()
    if not userinfo.get("email_verified") or not is_allowed_email(email):
        session.clear()
        return render_template(
            "login.html",
            oauth_ready=True,
            error="Prieiga leidžiama tik patvirtintoms CASPIAN darbo Google paskyroms.",
            allowed_domains=sorted(os.getenv("GOOGLE_ALLOWED_DOMAINS", "caspian.lt").split(",")),
        ), 403

    session[SESSION_USER_KEY] = {
        "email": email,
        "name": (userinfo.get("name") or email).strip(),
        "picture": userinfo.get("picture") or "",
    }
    target = safe_next_url(session.pop("login_next", None))
    return redirect(target)


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/", methods=["GET", "POST"])
@login_required
def index():
    single_result = None
    document_results = None
    error = None

    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "single":
                code = normalize_code(request.form.get("code", ""))
                desc = request.form.get("description", "").strip()

                if not (4 <= len(code) <= 14):
                    raise ValueError("Įveskite galiojančio formato muitinės kodą.")

                single_result = check_code(code, desc)

            elif action == "document":
                f = request.files.get("file")
                if not f or not f.filename:
                    raise ValueError("Pasirinkite dokumentą.")

                items = parse_document(f.filename, f.read())
                document_results = []

                for item in items:
                    result = check_code(item["code"], item.get("description", ""))
                    result["detected_label"] = item.get("label", "")
                    result["raw"] = item.get("raw", "")
                    document_results.append(result)

        except Exception as e:
            error = str(e)

    refresh = None
    if CACHE_DIR:
        try:
            p = CACHE_DIR / "last_refresh.json"
            if p.exists():
                refresh = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            refresh = None

    return render_template(
        "index.html",
        single_result=single_result,
        document_results=document_results,
        error=error,
        refresh=refresh,
        user=current_user(),
    )


@app.post("/admin/refresh-legal")
@login_required
def admin_refresh():
    if refresh_metadata is None:
        return jsonify({"ok": False, "error": "Legal refresh module unavailable"}), 503

    token = os.getenv("ADMIN_TOKEN", "")
    supplied = request.headers.get("X-Admin-Token") or request.form.get("token", "")

    if token and supplied != token:
        return jsonify({"ok": False, "error": "Unauthorized"}), 401

    report = refresh_metadata()
    return jsonify({"ok": True, "report": report})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
