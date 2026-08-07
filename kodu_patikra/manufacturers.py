
import json, re
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent.parent / "data" / "manufacturers_rules.json").read_text(encoding="utf-8"))

def norm(value):
    return re.sub(r"\D", "", value or "")

def _contains_any(text, words):
    t = (text or "").lower()
    return any(w.lower() in t for w in words)

def check_manufacturers(code, description=""):
    code = norm(code)
    if not code:
        return {"matched":False}

    # EX rules have priority over normal prefix rules.
    for rule in DATA.get("ex_rules", []):
        prefix = norm(rule["prefix"])
        if not code.startswith(prefix):
            continue

        for excluded in rule.get("exclude_prefixes", []):
            if code.startswith(norm(excluded)):
                return {
                    "matched":False,
                    "source":"833/2014 Annex XXIII",
                    "reason":f"EX išimtis: {rule.get('note','')}"
                }

        if rule.get("exclude_if_keywords") and _contains_any(description, rule["exclude_if_keywords"]):
            return {
                "matched":False,
                "source":"833/2014 Annex XXIII",
                "reason":f"EX aprašymo išimtis: {rule.get('note','')}"
            }

        if rule.get("manual_keywords") and _contains_any(description, rule["manual_keywords"]):
            return {
                "matched":False,
                "source":"833/2014 Annex XXIII",
                "reason":f"EX aprašymo išimtis: {rule.get('note','')}"
            }

        for conditional in rule.get("conditional_prefixes", []):
            if code.startswith(norm(conditional)):
                return {
                    "matched":None,
                    "technical_review":True,
                    "status":"MANUFACTURERS REVIEW",
                    "source":"833/2014 Annex XXIII",
                    "reason":rule.get("note","Reikalinga papildoma EX apimties patikra.")
                }

        return {
            "matched":True,
            "status":"MANUFACTURERS",
            "message":"MANUFACTURERS – reikalinga gamintojo deklaracija",
            "source":"Regulation (EU) No 833/2014 Annex XXIII",
            "rule":f"Ex {rule['prefix']}",
            "reason":rule.get("note","")
        }

    # Standard rows, including chapter-level entries (25, 26, 72, 76).
    matches = [p for p in DATA["include_prefixes"] if code.startswith(norm(p))]
    if matches:
        best = max(matches, key=len)
        return {
            "matched":True,
            "status":"MANUFACTURERS",
            "message":"MANUFACTURERS – reikalinga gamintojo deklaracija",
            "source":"Regulation (EU) No 833/2014 Annex XXIII",
            "rule":best
        }

    return {"matched":False}
