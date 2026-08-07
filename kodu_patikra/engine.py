
import csv
import re
from pathlib import Path

from .manufacturers import check_manufacturers
from .dual_use_lv import check_dual_use_lv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

PRIORITY = {
    "DUAL USE LV": 100,
    "DUAL USE LT": 80,
    "MANUFACTURERS": 60,
    "7KP": 50,
    "TECHNICAL REVIEW": 40,
    "NON DUAL": 0,
}

def norm(value):
    return re.sub(r"\D", "", value or "")

def load_csv(name):
    path = DATA_DIR / name
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def match_code(code, rule_code, mode="prefix"):
    c, r = norm(code), norm(rule_code)
    if not c or not r:
        return False
    return c == r if mode == "exact" else c.startswith(r)

def check_code(code, description=""):
    code = norm(code)
    hits = []
    technical = []

    # A. DUAL USE LV
    dual = check_dual_use_lv(code, description)
    for h in dual["hits"]:
        hits.append({
            "status": "DUAL USE LV",
            "source": h.get("group", "DUAL USE LV"),
            "description": h.get("description", "DUAL USE LV – tranzitas per RU draudžiamas"),
            "rule_code": h.get("rule_code", "")
        })
    technical.extend(dual["technical_review"])

    # B. MANUFACTURERS / Annex XXIII
    m = check_manufacturers(code, description)
    if m.get("matched") is True:
        hits.append({
            "status": "MANUFACTURERS",
            "source": m.get("source", "Regulation (EU) No 833/2014 Annex XXIII"),
            "description": m.get("message", "MANUFACTURERS – reikalinga gamintojo deklaracija"),
            "rule_code": m.get("rule", "")
        })
    elif m.get("technical_review"):
        technical.append({
            "group": "ANNEX XXIII EX",
            "rule_code": m.get("rule", ""),
            "message": m.get("reason", "Reikalinga MANUFACTURERS / ex apimties patikra.")
        })

    # C. DUAL USE LT
    for row in load_csv("dual_use_lt.csv"):
        rcode = row.get("code") or row.get("cn_code") or ""
        mode = (row.get("match") or "prefix").lower()
        if match_code(code, rcode, mode):
            hits.append({
                "status": row.get("status") or "DUAL USE LT",
                "source": row.get("source", "DUAL USE LT dataset"),
                "description": row.get("description", "DUAL USE LT – nevykstame per LT išorinį pasienį"),
                "rule_code": rcode
            })

    # D. 7KP
    for row in load_csv("7kp.csv"):
        rcode = row.get("code") or row.get("cn_code") or ""
        mode = (row.get("match") or "prefix").lower()
        if match_code(code, rcode, mode):
            hits.append({
                "status": row.get("status") or "7KP",
                "source": row.get("source", "7KP dataset"),
                "description": row.get("description", "7KP – rašome customs@caspian.lt"),
                "rule_code": rcode
            })

    # Confirmed internal workflow for 8543709099
    if code.startswith("8543709099") and not any(h["status"] == "7KP" for h in hits):
        hits.append({
            "status": "7KP",
            "source": "Vidinė Kodų patikros taisyklė",
            "description": "7KP – rašome customs@caspian.lt",
            "rule_code": "8543709099"
        })

    # E. Optional separate Annex VII correlation table.
    # IMPORTANT: this is only technical screening; it never cancels direct VII Part B hits.
    for row in load_csv("annex_vii_full.csv"):
        rcode = row.get("cn_code") or row.get("code") or ""
        mode = (row.get("match") or "prefix").lower()
        if not match_code(code, rcode, mode):
            continue
        technical.append({
            "group": "ANNEX VII CORRELATION",
            "rule_code": rcode,
            "control_code": row.get("control_code") or row.get("eu_code", ""),
            "control_text": row.get("control_text", ""),
            "message": "Atskira VII koreliacijos lentelė: CN sutapimas yra techninės Control text patikros signalas. Ji nepakeičia tiesioginio VII B sąrašo."
        })

    # Deduplicate hits
    unique = []
    seen = set()
    for h in hits:
        key = (h["status"], h.get("source", ""), h.get("rule_code", ""))
        if key not in seen:
            seen.add(key)
            unique.append(h)

    if unique:
        primary = max(unique, key=lambda x: PRIORITY.get(x["status"], 1))["status"]
    elif technical:
        primary = "TECHNICAL REVIEW"
    else:
        primary = "NON DUAL"

    return {
        "code": code,
        "description": description,
        "primary_status": primary,
        "hits": unique,
        "technical_review": technical,
        "non_dual": primary == "NON DUAL",
    }
