
import csv, json, re
from pathlib import Path
from .manufacturers import check_manufacturers

BASE = Path(__file__).resolve().parent.parent
DATA_DIR = BASE / "data"

PRIORITY = {"DUAL USE LV":100, "DUAL USE LT":80, "MANUFACTURERS":60, "7KP":50, "TECHNICAL REVIEW":40, "NON DUAL":0}

def norm(code):
    return re.sub(r"\D", "", code or "")

def _load_csv(name):
    p = DATA_DIR / name
    if not p.exists():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def _match(code, rule_code, mode="prefix"):
    c, r = norm(code), norm(rule_code)
    return c == r if mode == "exact" else c.startswith(r)

def check_code(code, description=""):
    code = norm(code)
    hits = []
    technical = []

    # 1) Full MANUFACTURERS / Annex XXIII snapshot.
    m = check_manufacturers(code, description)
    if m.get("matched") is True:
        hits.append({
            "status":"MANUFACTURERS",
            "source":m.get("source"),
            "description":m.get("message"),
            "rule_code":m.get("rule","")
        })
    elif m.get("technical_review"):
        technical.append({
            "control_code":"XXIII EX",
            "control_text":m.get("reason",""),
            "source":m.get("source","833/2014 Annex XXIII"),
            "message":"Reikalinga papildoma MANUFACTURERS / EX apimties patikra."
        })

    # 2) Company-controlled datasets, if present.
    mapping = {
        "dual_use_lv.csv":"DUAL USE LV",
        "dual_use_lt.csv":"DUAL USE LT",
        "7kp.csv":"7KP",
    }
    for filename, default_status in mapping.items():
        for row in _load_csv(filename):
            rcode = row.get("code") or row.get("cn_code") or ""
            mode = (row.get("match") or "prefix").lower()
            if _match(code, rcode, mode):
                hits.append({
                    "status":row.get("status") or default_status,
                    "source":row.get("source","company dataset"),
                    "description":row.get("description",""),
                    "rule_code":rcode
                })

    # 3) Annex VII correlation, if supplied.
    for row in _load_csv("annex_vii_full.csv"):
        rcode = row.get("cn_code") or row.get("code") or ""
        if not _match(code, rcode, row.get("match","prefix")):
            continue
        control = row.get("control_text","")
        control_code = row.get("control_code") or row.get("eu_code","")
        # CN correlation is NEVER automatic DUAL USE LV.
        technical.append({
            "control_code":control_code,
            "control_text":control,
            "source":row.get("source","Annex VII correlation"),
            "message":"CN koreliacija rasta. DUAL USE LV taikoma tik jei konkreti prekė faktiškai atitinka Control text."
        })

    # Special confirmed workflow for 8543709099: 7KP must be checked.
    if code.startswith("8543709099") and not any(h["status"]=="7KP" for h in hits):
        hits.append({
            "status":"7KP",
            "source":"Vidinė Kodų patikros taisyklė",
            "description":"7KP – rašome customs@caspian.lt",
            "rule_code":"8543709099"
        })

    # Deduplicate.
    out, seen = [], set()
    for h in hits:
        key = (h["status"], h.get("rule_code",""), h.get("source",""))
        if key not in seen:
            seen.add(key); out.append(h)

    if out:
        primary = max(out, key=lambda h: PRIORITY.get(h["status"],1))["status"]
    elif technical:
        primary = "TECHNICAL REVIEW"
    else:
        primary = "NON DUAL"

    return {
        "code":code,
        "description":description,
        "primary_status":primary,
        "hits":out,
        "technical_review":technical,
        "non_dual":primary=="NON DUAL"
    }
