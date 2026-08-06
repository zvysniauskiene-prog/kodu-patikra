import csv, json, os, sqlite3
from pathlib import Path
from typing import Iterable

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("DATABASE_PATH", BASE_DIR / "data" / "app.db"))
RULES_CSV = BASE_DIR / "data" / "rules.csv"
SOURCES_JSON = BASE_DIR / "data" / "eurlex_sources.json"

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH); con.row_factory = sqlite3.Row; return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS rules (id INTEGER PRIMARY KEY AUTOINCREMENT, priority INTEGER NOT NULL DEFAULT 100, group_name TEXT NOT NULL, match_type TEXT NOT NULL CHECK(match_type IN ('exact','prefix')), cn_pattern TEXT NOT NULL, result_code TEXT NOT NULL, label TEXT NOT NULL, description TEXT NOT NULL, legal_basis TEXT, requires_technical_review INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1, source_id TEXT, source_version TEXT, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE INDEX IF NOT EXISTS idx_rules_pattern ON rules(cn_pattern);
        CREATE TABLE IF NOT EXISTS eurlex_sources (celex TEXT PRIMARY KEY, name TEXT NOT NULL, language TEXT NOT NULL DEFAULT 'LT', last_hash TEXT, last_checked_at TEXT, last_changed_at TEXT, current_url TEXT, status TEXT NOT NULL DEFAULT 'new');
        CREATE TABLE IF NOT EXISTS eurlex_changes (id INTEGER PRIMARY KEY AUTOINCREMENT, celex TEXT NOT NULL, detected_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, old_hash TEXT, new_hash TEXT NOT NULL, url TEXT, reviewed INTEGER NOT NULL DEFAULT 0, note TEXT);
        CREATE TABLE IF NOT EXISTS sync_runs (id INTEGER PRIMARY KEY AUTOINCREMENT, started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, source TEXT NOT NULL, status TEXT NOT NULL, details TEXT);
        """)
        cols = {r[1] for r in con.execute("PRAGMA table_info(rules)")}
        for name in ("source_id", "source_version"):
            if name not in cols: con.execute(f"ALTER TABLE rules ADD COLUMN {name} TEXT")
        if con.execute("SELECT COUNT(*) FROM rules").fetchone()[0] == 0 and RULES_CSV.exists(): import_rules_csv(con, RULES_CSV)
        if con.execute("SELECT COUNT(*) FROM eurlex_sources").fetchone()[0] == 0 and SOURCES_JSON.exists():
            sources = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))
            con.executemany("INSERT OR IGNORE INTO eurlex_sources(celex,name,language) VALUES(?,?,?)", [(s["celex"],s["name"],s.get("language","LT")) for s in sources])

def normalize_cn(value):
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    if not 4 <= len(digits) <= 10: raise ValueError("CN kodas turi turėti 4–10 skaitmenų")
    return digits

def _parse_rows(rows):
    out=[]
    for r in rows:
        out.append((int(r.get("priority") or 100),str(r["group_name"]).strip(),str(r.get("match_type","prefix")).strip(),normalize_cn(r["cn_pattern"]),str(r["result_code"]).strip(),str(r["label"]).strip(),str(r["description"]).strip(),str(r.get("legal_basis","")).strip(),int(str(r.get("requires_technical_review","false")).lower() in {"1","true","yes"}),int(str(r.get("active","true")).lower() in {"1","true","yes"}),str(r.get("source_id","")).strip(),str(r.get("source_version","")).strip()))
    return out

def import_rules_csv(con, path):
    with path.open("r",encoding="utf-8-sig",newline="") as f: parsed=_parse_rows(csv.DictReader(f))
    con.executemany("INSERT INTO rules(priority,group_name,match_type,cn_pattern,result_code,label,description,legal_basis,requires_technical_review,active,source_id,source_version) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",parsed); return len(parsed)

def replace_rules_from_rows(rows: Iterable[dict]):
    parsed=_parse_rows(rows)
    with connect() as con:
        con.execute("DELETE FROM rules")
        con.executemany("INSERT INTO rules(priority,group_name,match_type,cn_pattern,result_code,label,description,legal_basis,requires_technical_review,active,source_id,source_version) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",parsed)
    return len(parsed)
