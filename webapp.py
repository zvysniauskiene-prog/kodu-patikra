

import os
import json
from flask import Flask, render_template, request, jsonify
from kodu_patikra.engine import check_code
from kodu_patikra.document_parser import parse_document, normalize_code

try:
    from kodu_patikra.legal_sources import refresh_metadata
    from kodu_patikra.config import CACHE_DIR
except Exception:
    refresh_metadata = None
    CACHE_DIR = None

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024

@app.get("/health")
def health():
    return {"ok": True}

@app.route("/", methods=["GET", "POST"])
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
                    result = check_code(
                        item["code"],
                        item.get("description", "")
                    )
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
        refresh=refresh
    )

@app.post("/admin/refresh-legal")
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
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000"))
    )
