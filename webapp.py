
import os, time, json
from collections import defaultdict, deque
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from kodu_patikra.engine import check_code
from kodu_patikra.document_parser import parse_document, normalize_code
from kodu_patikra.auth import authenticate, login_required, SESSION_KEY

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024
app.secret_key = os.getenv("SECRET_KEY") or os.urandom(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=60*60*8,
)

FAIL_LIMIT = 8
FAIL_WINDOW = 15*60
fails = defaultdict(deque)

def client_ip():
    x = request.headers.get("X-Forwarded-For","")
    return x.split(",")[0].strip() if x else (request.remote_addr or "unknown")

def blocked(ip):
    now=time.time()
    q=fails[ip]
    while q and now-q[0] > FAIL_WINDOW:
        q.popleft()
    return len(q)>=FAIL_LIMIT

@app.get("/health")
def health():
    return {"ok":True}

@app.route("/login", methods=["GET","POST"])
def login():
    if session.get(SESSION_KEY):
        return redirect(url_for("index"))
    error=None
    if request.method=="POST":
        ip=client_ip()
        if blocked(ip):
            error="Per daug nesėkmingų bandymų. Pabandykite po 15 minučių."
        elif authenticate(request.form.get("username",""), request.form.get("password","")):
            session.clear()
            session[SESSION_KEY]=request.form.get("username","").strip()
            session.permanent=True
            fails.pop(ip,None)
            return redirect(url_for("index"))
        else:
            fails[ip].append(time.time())
            error="Neteisingas vartotojo vardas arba slaptažodis."
    return render_template("login.html", error=error)

@app.post("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/", methods=["GET","POST"])
@login_required
def index():
    single_result=None
    document_results=None
    error=None

    if request.method=="POST":
        try:
            action=request.form.get("action")
            if action=="single":
                code=normalize_code(request.form.get("code",""))
                desc=request.form.get("description","").strip()
                single_result=check_code(code,desc)
            elif action=="document":
                f=request.files.get("file")
                if not f or not f.filename:
                    raise ValueError("Pasirinkite dokumentą.")
                items=parse_document(f.filename,f.read())
                document_results=[]
                for item in items:
                    r=check_code(item["code"],item.get("description",""))
                    r["detected_label"]=item.get("label","")
                    r["raw"]=item.get("raw","")
                    document_results.append(r)
        except Exception as e:
            error=str(e)

    return render_template(
        "index.html",
        single_result=single_result,
        document_results=document_results,
        error=error,
        refresh=None,
        auth_user=session.get(SESSION_KEY)
    )

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.getenv("PORT","5000")))
