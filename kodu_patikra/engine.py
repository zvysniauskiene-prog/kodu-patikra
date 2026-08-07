\
import csv
import json
import re
from pathlib import Path
from typing import Dict, List

from .config import DATA_DIR, STATUS_PRIORITY

def norm(code: str) -> str:
    return re.sub(r"\D", "", code or "")

def _load_seed():
    return json.loads((DATA_DIR / "rules_seed.json").read_text(encoding="utf-8"))

def _load_optional_csv(name: str):
    path = DATA_DIR / name
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def match_code(code: str, rule_code: str, mode="prefix") -> bool:
    code, rule_code = norm(code), norm(rule_code)
    if not code or not rule_code:
        return False
    if mode == "exact":
        return code == rule_code
    return code.startswith(rule_code)

def text_satisfies_control(description: str, control_text: str, control_code: str) -> bool:
    """
    Conservative matcher.
    It only automatically confirms a few unambiguous phrases.
    Complex Control text ALWAYS remains technical review unless there is
    a strong product-description match.
    """
    d = (description or "").lower()
    if not d.strip():
        return False
    if control_code == "X.A.I.003.d":
        strong = ["pulse amplifier", "pulse amplifiers", "impulsinis stiprintuvas",
                  "impulsinis stiprintuv", "импульсный усилитель"]
        return any(x in d for x in strong)
    return False

def check_code(code: str, description: str = "") -> Dict:
    code = norm(code)
    seed = _load_seed()
    hits: List[Dict] = []
    technical = []

    # Full company datasets, if supplied.
    for filename in ["dual_use_lv.csv","dual_use_lt.csv","manufacturers.csv","7kp.csv"]:
        for row in _load_optional_csv(filename):
            rcode = row.get("code") or row.get("cn_code") or ""
            mode = (row.get("match") or "prefix").lower()
            if match_code(code, rcode, mode):
                status = row.get("status") or {
                    "dual_use_lv.csv":"DUAL USE LV",
                    "dual_use_lt.csv":"DUAL USE LT",
                    "manufacturers.csv":"MANUFACTURERS",
                    "7kp.csv":"7KP"
                }[filename]
                hits.append({
                    "status": status,
                    "source": row.get("source","company dataset"),
                    "description": row.get("description",""),
                    "rule_code": rcode
                })

    # Confirmed seed rules.
    for rule in seed["manual_confirmed_rules"]:
        if not match_code(code, rule["code"], rule.get("match","prefix")):
            continue
        status = rule["status"]
        if status == "ANNEX_VII_CANDIDATE":
            control_code = rule.get("control_code","")
            control_text = rule.get("control_text","")
            if text_satisfies_control(description, control_text, control_code):
                hits.append({
                    "status":"DUAL USE LV",
                    "source":rule.get("source","Annex VII"),
                    "description":f"{control_code}: {control_text}. Prekės aprašymas aiškiai atitinka Control text.",
                    "rule_code":rule["code"]
                })
            else:
                technical.append({
                    "control_code":control_code,
                    "control_text":control_text,
                    "source":rule.get("source","Annex VII"),
                    "message":"CN koreliacija rasta, bet DUAL USE LV negali būti taikoma vien pagal kodą. Reikia patikrinti konkrečius techninius parametrus / Control text."
                })
        elif status == "7KP_CHECK":
            # Workflow rule: code must be checked in 7KP; if complete 7KP dataset exists,
            # it will create a concrete 7KP hit above. Otherwise keep visible pending status.
            if not any(h["status"]=="7KP" for h in hits):
                hits.append({
                    "status":"7KP",
                    "source":rule.get("source","internal rule"),
                    "description":"7KP patikra privaloma; rašome customs@caspian.lt pagal vidinę taisyklę.",
                    "rule_code":rule["code"]
                })
        else:
            hits.append({
                "status":status,
                "source":rule.get("source","seed"),
                "description":rule.get("description",""),
                "rule_code":rule["code"]
            })

    # Remove duplicates
    unique = []
    seen = set()
    for h in hits:
        key = (h["status"], h.get("source",""), h.get("rule_code",""))
        if key not in seen:
            seen.add(key); unique.append(h)

    if unique:
        primary = max(unique, key=lambda x: STATUS_PRIORITY.get(x["status"], 1))["status"]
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
        "non_dual": primary == "NON DUAL"
    }
