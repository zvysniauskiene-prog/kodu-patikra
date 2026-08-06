import csv
import io
import os
from contextlib import asynccontextmanager
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from openpyxl import Workbook, load_workbook

from .checker import check_code
from .db import connect, init_db, replace_rules_from_rows
from .eurlex import check_all_sources

BASE_DIR = Path(__file__).resolve().parent
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "change-me")
CHECK_HOURS = int(os.getenv("EURLEX_CHECK_HOURS", "12"))
scheduler = BackgroundScheduler(timezone="UTC")


def require_admin(token: str | None):
    if not token or token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Neteisingas administratoriaus raktas")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler.add_job(check_all_sources, "interval", hours=CHECK_HOURS, id="eurlex", replace_existing=True)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)

app = FastAPI(title="CN sankcijų tikrintuvas", version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "static")


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/check")
def api_check(cn: str = Form(...), description: str = Form(""), destination: str = Form(""), route: str = Form("")):
    try:
        return check_code(cn, description, destination, route)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@app.post("/api/check-json")
def api_check_json(payload: dict):
    try:
        return check_code(payload.get("cn", ""), payload.get("description", ""), payload.get("destination", ""), payload.get("route", ""))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@app.post("/api/check-file")
async def check_file(file: UploadFile = File(...)):
    content = await file.read()
    results = []
    if file.filename and file.filename.lower().endswith(".xlsx"):
        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        ws = wb.active
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row or row[0] is None:
                continue
            try:
                results.append(check_code(str(row[0]), str(row[1] or "") if len(row) > 1 else ""))
            except ValueError as exc:
                results.append({"cn": str(row[0]), "status": "ERROR", "label": "KLAIDA", "description": str(exc)})
    else:
        text = content.decode("utf-8-sig")
        for row in csv.DictReader(io.StringIO(text)):
            try:
                results.append(check_code(row.get("cn", ""), row.get("description", "")))
            except ValueError as exc:
                results.append({"cn": row.get("cn", ""), "status": "ERROR", "label": "KLAIDA", "description": str(exc)})
    return results


@app.post("/api/export")
def export(payload: dict):
    items = payload.get("items", [])
    wb = Workbook()
    ws = wb.active
    ws.title = "Patikra"
    ws.append(["CN kodas", "Rezultatas", "Veiksmas", "Teisinis pagrindas", "Techninė peržiūra"])
    for item in items:
        ws.append([item.get("cn"), item.get("label"), item.get("description"), item.get("legal_basis"), "TAIP" if item.get("technical_review") else "NE"])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=cn-patikra.xlsx"})


@app.get("/api/eurlex/status")
def eurlex_status():
    with connect() as con:
        sources = [dict(r) for r in con.execute("SELECT * FROM eurlex_sources ORDER BY celex")]
        changes = [dict(r) for r in con.execute("SELECT * FROM eurlex_changes ORDER BY detected_at DESC LIMIT 50")]
    return {"sources": sources, "changes": changes}


@app.post("/api/admin/eurlex/check")
def admin_check_eurlex(x_admin_token: str | None = Header(None)):
    require_admin(x_admin_token)
    return check_all_sources()


@app.post("/api/admin/rules/import")
async def admin_import_rules(file: UploadFile = File(...), x_admin_token: str | None = Header(None)):
    require_admin(x_admin_token)
    content = await file.read()
    rows = []
    if file.filename and file.filename.lower().endswith(".xlsx"):
        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        ws = wb.active
        headers = [str(c.value or "").strip() for c in ws[1]]
        for values in ws.iter_rows(min_row=2, values_only=True):
            rows.append(dict(zip(headers, values)))
    else:
        rows = list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))
    return {"imported": replace_rules_from_rows(rows)}
