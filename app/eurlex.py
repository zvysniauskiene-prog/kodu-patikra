import hashlib, os, requests
from datetime import datetime, timezone
from bs4 import BeautifulSoup
from .db import connect, replace_rules_from_rows

HEADERS={"User-Agent":"Proverka-kodov-Zarina/2.0 (compliance checker)"}
PROJECT_API_URL=os.getenv("PROJECT_RULES_API_URL","").strip()
PROJECT_API_TOKEN=os.getenv("PROJECT_RULES_API_TOKEN","").strip()

def eurlex_url(celex,language="LT"): return f"https://eur-lex.europa.eu/legal-content/{language}/TXT/HTML/?uri=CELEX:{celex}"
def fetch_document_hash(celex,language="LT"):
    url=eurlex_url(celex,language); r=requests.get(url,headers=HEADERS,timeout=40); r.raise_for_status(); soup=BeautifulSoup(r.text,"html.parser")
    for tag in soup(["script","style","noscript"]): tag.decompose()
    text=" ".join(soup.get_text(" ",strip=True).split())
    if len(text)<500: raise RuntimeError("EUR-Lex grąžino per mažai teksto")
    return hashlib.sha256(text.encode()).hexdigest(),url

def check_all_sources():
    now=datetime.now(timezone.utc).isoformat(); events=[]
    with connect() as con:
        for src in con.execute("SELECT * FROM eurlex_sources ORDER BY celex").fetchall():
            try:
                new_hash,url=fetch_document_hash(src["celex"],src["language"]); changed=bool(src["last_hash"] and src["last_hash"]!=new_hash)
                if changed: con.execute("INSERT INTO eurlex_changes(celex,old_hash,new_hash,url) VALUES(?,?,?,?)",(src["celex"],src["last_hash"],new_hash,url))
                con.execute("UPDATE eurlex_sources SET last_hash=?,last_checked_at=?,last_changed_at=CASE WHEN ? THEN ? ELSE last_changed_at END,current_url=?,status=? WHERE celex=?",(new_hash,now,int(changed),now,url,"changed" if changed else "ok",src["celex"]))
                events.append({"celex":src["celex"],"changed":changed,"url":url,"status":"ok"})
            except Exception as exc:
                con.execute("UPDATE eurlex_sources SET last_checked_at=?,status=? WHERE celex=?",(now,f"error: {exc}",src["celex"])); events.append({"celex":src["celex"],"status":"error","error":str(exc)})
    return events

def sync_project_rules():
    if not PROJECT_API_URL: return {"status":"skipped","reason":"PROJECT_RULES_API_URL nenustatytas"}
    headers={"Accept":"application/json"}
    if PROJECT_API_TOKEN: headers["Authorization"]=f"Bearer {PROJECT_API_TOKEN}"
    try:
        r=requests.get(PROJECT_API_URL,headers=headers,timeout=60); r.raise_for_status(); payload=r.json(); rows=payload.get("rules",payload if isinstance(payload,list) else [])
        count=replace_rules_from_rows(rows)
        with connect() as con: con.execute("INSERT INTO sync_runs(source,status,details) VALUES(?,?,?)",("project_api","ok",f"importuota {count}"))
        return {"status":"ok","imported":count}
    except Exception as exc:
        with connect() as con: con.execute("INSERT INTO sync_runs(source,status,details) VALUES(?,?,?)",("project_api","error",str(exc)))
        return {"status":"error","error":str(exc)}

def daily_update(): return {"eurlex":check_all_sources(),"project_rules":sync_project_rules()}
