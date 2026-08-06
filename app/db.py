import csv
import json
import os
import sqlite3
from pathlib import Path
from typing import Iterable

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("DATABASE_PATH", BASE_DIR / "data" / "app.db"))
RULES_CSV = BASE_DIR / "data" / "rules.csv"
SOURCES_JSON = BASE_DIR / "data" / "eurlex_sources.json"


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    with connect() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                priority INTEGER NOT NULL DEFAULT 100,
                group_name TEXT NOT NULL,
                match_type TEXT NOT NULL CHECK(match_type IN ('exact','prefix')),
                cn_pattern TEXT NOT NULL,
                result_code TEXT NOT NULL,
                label TEXT NOT NULL,
                description TEXT NOT NULL,
                legal_basis TEXT,
                requires_technical_review INTEGER NOT NULL DEFAULT 0,
                active INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_rules_pattern ON rules(cn_pattern);
            CREATE TABLE IF NOT EXISTS eurlex_sources (
                celex TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'LT',
                last_hash TEXT,
                last_checked_at TEXT,
                last_changed_at TEXT,
                current_url TEXT,
                status TEXT NOT NULL DEFAULT 'new'
            );
            CREATE TABLE IF NOT EXISTS eurlex_changes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                celex TEXT NOT NULL,
                detected_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                old_hash TEXT,
                new_hash TEXT NOT NULL,
                url TEXT,
                reviewed INTEGER NOT NULL DEFAULT 0,
                note TEXT
            );
            """
        )
        count = con.execute("SELECT COUNT(*) FROM rules").fetchone()[0]
        if count == 0 and RULES_CSV.exists():
            import_rules_csv(con, RULES_CSV)
        source_count = con.execute("SELECT COUNT(*) FROM eurlex_sources").fetchone()[0]
        if source_count == 0 and SOURCES_JSON.exists():
            sources = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))
            con.executemany(
                "INSERT OR IGNORE INTO eurlex_sources(celex,name,language) VALUES(?,?,?)",
                [(s["celex"], s["name"], s.get("language", "LT")) for s in sources],
            )


def normalize_cn(value: str) -> str:
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    if not 4 <= len(digits) <= 10:
        raise ValueError("CN kodas turi turėti 4–10 skaitmenų")
    return digits


def import_rules_csv(con: sqlite3.Connection, path: Path) -> int:
    rows = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            pattern = normalize_cn(r["cn_pattern"])
            rows.append((
                int(r.get("priority") or 100), r["group_name"].strip(), r["match_type"].strip(),
                pattern, r["result_code"].strip(), r["label"].strip(), r["description"].strip(),
                r.get("legal_basis", "").strip(), int(str(r.get("requires_technical_review", "false")).lower() in {"1","true","yes"}),
                int(str(r.get("active", "true")).lower() in {"1","true","yes"})
            ))
    con.executemany(
        """INSERT INTO rules(priority,group_name,match_type,cn_pattern,result_code,label,description,legal_basis,requires_technical_review,active)
           VALUES(?,?,?,?,?,?,?,?,?,?)""", rows)
    return len(rows)


def replace_rules_from_rows(rows: Iterable[dict]) -> int:
    parsed = []
    for r in rows:
        parsed.append((
            int(r.get("priority") or 100), str(r["group_name"]).strip(), str(r.get("match_type", "prefix")).strip(),
            normalize_cn(r["cn_pattern"]), str(r["result_code"]).strip(), str(r["label"]).strip(),
            str(r["description"]).strip(), str(r.get("legal_basis", "")).strip(),
            int(str(r.get("requires_technical_review", "false")).lower() in {"1","true","yes"}),
            int(str(r.get("active", "true")).lower() in {"1","true","yes"})
        ))
    with connect() as con:
        con.execute("DELETE FROM rules")
        con.executemany(
            """INSERT INTO rules(priority,group_name,match_type,cn_pattern,result_code,label,description,legal_basis,requires_technical_review,active)
               VALUES(?,?,?,?,?,?,?,?,?,?)""", parsed)
    return len(parsed)
