
import json
from pathlib import Path
from .code_match import norm, code_matches

DATA = json.loads(
    (Path(__file__).resolve().parent.parent / "data" / "dual_use_lt_rules.json")
    .read_text(encoding="utf-8")
)

def check_dual_use_lt(code, description=""):
    code = norm(code)
    hits = []
    for rule in DATA["rules"]:
        if code_matches(code, rule["code"], "prefix"):
            hits.append({
                "status":"DUAL USE LT",
                "source":"LR Vyriausybės nutarimas Nr. 512 – Nacionalinis kontroliuojamų dvejopo naudojimo prekių sąrašas",
                "rule_code":rule["code"],
                "description":DATA["message"],
                "goods_description":rule.get("description","")
            })
    # Most-specific match first, though all can be kept for audit.
    hits.sort(key=lambda x: len(x["rule_code"]), reverse=True)
    return hits
