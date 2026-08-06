import csv, io, os
from contextlib import asynccontextmanager
from pathlib import Path
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from openpyxl import Workbook, load_workbook
from .checker import check_code
from .db import connect, init_db, replace_rules_from_rows
from .eurlex import daily_update
from .parsers import parse_upload

BASE_DIR=Path(__file__).resolve().parent
ADMIN_TOKEN=os.getenv("ADMIN_TOKEN","change-me")
UPDATE_HOUR=int(os.getenv("DAILY_UPDATE_HOUR_UTC","2"))
scheduler=BackgroundScheduler(timezone="UTC")
def require_admin(token):
    if not token or token!=ADMIN_TOKEN: raise HTTPException(401,"Neteisingas administratoriaus raktas")
@asynccontextmanager
async def lifespan(app):
    init_db(); scheduler.add_job(daily_update,"cron",hour=UPDATE_HOUR,minute=0,id="daily-update",replace_existing=True); scheduler.start(); yield; scheduler.shutdown(wait=False)
app=FastAPI(title="Proverka kodov Zarina – CN sankcijų tikrintuvas",version="2.0.0",lifespan=lifespan)
app.mount("/static",StaticFiles(directory=BASE_DIR/"static"),name="static"); templates=Jinja2Templates(directory=BASE_DIR/"static")
@app.get("/",response_class=HTMLResponse)
def home(request:Request): return templates.TemplateResponse("index.html",{"request":request})
@app.head("/")
def head_home(): return {}
@app.get("/health")
def health(): return {"ok":True,"version":"2.0.0"}
@app.post("/api/check")
def api_check(cn:str=Form(...),description:str=Form(""),destination:str=Form(""),route:str=Form("")):
    try:return check_code(cn,description,destination,route)
    except ValueError as exc:raise HTTPException(422,str(exc))
@app.post("/api/check-json")
def api_check_json(payload:dict):
    try:return check_code(payload.get("cn",""),payload.get("description",""),payload.get("destination",""),payload.get("route",""))
    except ValueError as exc:raise HTTPException(422,str(exc))
@app.post("/api/check-file")
async def check_file(file:UploadFile=File(...),destination:str=Form(""),route:str=Form("")):
    try: rows=parse_upload(file.filename or "",await file.read())
    except ValueError as exc: raise HTTPException(415,str(exc))
    results=[]
    for row in rows:
        try: results.append(check_code(row.get("cn",""),row.get("description",""),destination,route))
        except ValueError as exc: results.append({"cn":row.get("cn",""),"status":"ERROR","label":"KLAIDA","description":str(exc),"statuses":[]})
    return results
@app.post("/api/export")
def export(payload:dict):
    wb=Workbook();ws=wb.active;ws.title="Patikra";ws.append(["CN kodas","Statusai","Veiksmai","Teisinis pagrindas","Techninė peržiūra"])
    for item in payload.get("items",[]): ws.append([item.get("cn"),item.get("label"),item.get("description"),item.get("legal_basis"),"TAIP" if item.get("technical_review") else "NE"])
    buf=io.BytesIO();wb.save(buf);buf.seek(0);return StreamingResponse(buf,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers={"Content-Disposition":"attachment; filename=cn-patikra.xlsx"})
@app.get("/api/eurlex/status")
def status():
    with connect() as con:return {"sources":[dict(r) for r in con.execute("SELECT * FROM eurlex_sources ORDER BY celex")],"changes":[dict(r) for r in con.execute("SELECT * FROM eurlex_changes ORDER BY detected_at DESC LIMIT 50")],"sync_runs":[dict(r) for r in con.execute("SELECT * FROM sync_runs ORDER BY started_at DESC LIMIT 20")]}
@app.post("/api/admin/update")
def admin_update(x_admin_token:str|None=Header(None)): require_admin(x_admin_token);return daily_update()
@app.post("/api/admin/rules/import")
async def admin_import_rules(file:UploadFile=File(...),x_admin_token:str|None=Header(None)):
    require_admin(x_admin_token);content=await file.read();rows=[]
    if file.filename and file.filename.lower().endswith(".xlsx"):
        wb=load_workbook(io.BytesIO(content),read_only=True,data_only=True);ws=wb.active;headers=[str(c.value or "").strip() for c in ws[1]]
        for vals in ws.iter_rows(min_row=2,values_only=True): rows.append(dict(zip(headers,vals)))
    else: rows=list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))
    return {"imported":replace_rules_from_rows(rows)}
