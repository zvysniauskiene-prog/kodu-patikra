
import csv
from pathlib import Path

from .code_match import norm, code_matches
from .manufacturers import check_manufacturers
from .dual_use_lv import check_dual_use_lv
from .dual_use_lt import check_dual_use_lt

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

PRIORITY = {
    "DUAL USE LV":100,
    "DUAL USE LT":80,
    "MANUFACTURERS":60,
    "7KP":50,
    "TECHNICAL REVIEW":40,
    "NON DUAL":0,
}

def load_csv(name):
    p = DATA_DIR / name
    if not p.exists():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def check_code(code, description=""):
    code = norm(code)
    hits = []
    technical = []

    # DUAL USE LV
    lv = check_dual_use_lv(code, description)
    for h in lv["hits"]:
        hits.append({
            "status":"DUAL USE LV",
            "source":h.get("group","DUAL USE LV"),
            "description":h.get("description","DUAL USE LV – tranzitas per RU draudžiamas"),
            "rule_code":h.get("rule_code","")
        })
    technical.extend(lv.get("technical_review", []))

    # DUAL USE LT — full current national list
    for h in check_dual_use_lt(code, description):
        hits.append(h)

    # MANUFACTURERS
    m = check_manufacturers(code, description)
    if m.get("matched") is True:
        hits.append({
            "status":"MANUFACTURERS",
            "source":m.get("source","Regulation (EU) No 833/2014 Annex XXIII"),
            "description":m.get("message","MANUFACTURERS – reikalinga gamintojo deklaracija"),
            "rule_code":m.get("rule","")
        })
    elif m.get("technical_review"):
        technical.append({
            "group":"ANNEX XXIII EX",
            "rule_code":m.get("rule",""),
            "message":m.get("reason","Reikalinga MANUFACTURERS / ex apimties patikra.")
        })

    # 7KP company list — same trailing-zero aware matcher.
    for row in load_csv("7kp.csv"):
        rcode = row.get("code") or row.get("cn_code") or ""
        mode = (row.get("match") or "prefix").lower()
        if code_matches(code, rcode, mode):
            hits.append({
                "status":row.get("status") or "7KP",
                "source":row.get("source","7KP dataset"),
                "description":row.get("description","7KP – rašome customs@caspian.lt"),
                "rule_code":rcode
            })

    # Confirmed workflow
    if code_matches(code, "8543709099", "exact") and not any(h["status"]=="7KP" for h in hits):
        hits.append({
            "status":"7KP",
            "source":"Vidinė Kodų patikros taisyklė",
            "description":"7KP – rašome customs@caspian.lt",
            "rule_code":"8543709099"
        })

    # Optional Annex VII correlation — trailing-zero aware.
    for row in load_csv("annex_vii_full.csv"):
        rcode = row.get("cn_code") or row.get("code") or ""
        mode = (row.get("match") or "prefix").lower()
        if code_matches(code, rcode, mode):
            technical.append({
                "group":"ANNEX VII CORRELATION",
                "rule_code":rcode,
                "control_code":row.get("control_code") or row.get("eu_code",""),
                "control_text":row.get("control_text",""),
                "message":"VII koreliacijos lentelė – papildoma Control text techninė patikra."
            })

    # Deduplicate
    unique=[]; seen=set()
    for h in hits:
        key=(h["status"],h.get("source",""),h.get("rule_code",""))
        if key not in seen:
            seen.add(key); unique.append(h)

    if unique:
        primary=max(unique,key=lambda h:PRIORITY.get(h["status"],1))["status"]
    elif technical:
        primary="TECHNICAL REVIEW"
    else:
        primary="NON DUAL"

    return {
        "code":code,
        "description":description,
        "primary_status":primary,
        "hits":unique,
        "technical_review":technical,
        "non_dual":primary=="NON DUAL"
    }
