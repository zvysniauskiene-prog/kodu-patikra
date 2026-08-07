
import json, re
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent.parent / "data" / "dual_use_lv_rules.json").read_text(encoding="utf-8"))

def norm(v):
    return re.sub(r"\D", "", v or "")

def has_any(text, words):
    t=(text or "").lower()
    return any(w.lower() in t for w in words)

def _prefix_hit(code, prefixes):
    hits=[p for p in prefixes if code.startswith(norm(p))]
    return max(hits, key=len) if hits else None

def check_dual_use_lv(code, description=""):
    code=norm(code)
    desc=description or ""
    hits=[]
    technical=[]

    # VII B: every listed CN correlation is a DUAL USE LV candidate,
    # but actual control text/technical scope must be satisfied.
    g=DATA["groups"]["ANNEX_VII_PART_B"]
    p=_prefix_hit(code,g["prefixes"])
    if p:
        technical.append({
            "group":"ANNEX VII PART B",
            "status":"DUAL USE LV REVIEW",
            "rule_code":p,
            "message":"Kodas yra VII priedo B dalies sąraše. Reikia patikrinti, ar konkreti prekė atitinka atitinkamą Control text; jei atitinka – DUAL USE LV, tranzitas per RU draudžiamas."
        })

    # XI Part A - Chapter 88, only when goods are actually aircraft/spacecraft/parts thereof.
    g=DATA["groups"]["ANNEX_XI_PART_A"]
    if code.startswith("88"):
        if has_any(desc,g["description_keywords"]):
            hits.append({"status":"DUAL USE LV","group":"ANNEX XI PART A","rule_code":"88","description":g["message"]})
        else:
            technical.append({
                "group":"ANNEX XI PART A","rule_code":"88",
                "message":"KN 88 yra XI priedo A dalyje, tačiau reikia patvirtinti, kad prekė yra Aircraft, spacecraft, and parts thereof."
            })

    # XI normal
    g=DATA["groups"]["ANNEX_XI_NORMAL"]
    p=_prefix_hit(code,g["prefixes"])
    if p:
        hits.append({"status":"DUAL USE LV","group":"ANNEX XI","rule_code":p,"description":g["message"]})

    # XI ex rules: only if description satisfies the ex scope.
    for r in DATA["groups"]["ANNEX_XI_EX"]["rules"]:
        if not code.startswith(norm(r["prefix"])):
            continue
        ok=True
        if r.get("include_keywords") and not has_any(desc,r["include_keywords"]):
            ok=False
        if r.get("required_context_keywords") and not has_any(desc,r["required_context_keywords"]):
            ok=False
        if ok:
            hits.append({
                "status":"DUAL USE LV","group":"ANNEX XI EX","rule_code":r["prefix"],
                "description":"DUAL USE LV – " + r["note"] + " – tranzitas per RU draudžiamas"
            })
        else:
            technical.append({
                "group":"ANNEX XI EX","rule_code":r["prefix"],
                "message":"Kodas yra XI priedo ex pozicijoje, bet reikia patikrinti prekės paskirtį/aprašymą: "+r["note"]
            })

    # XX
    g=DATA["groups"]["ANNEX_XX"]
    p=_prefix_hit(code,g["prefixes"])
    if p:
        hits.append({"status":"DUAL USE LV","group":"ANNEX XX","rule_code":p,"description":g["message"]})

    # XXXVII - direct transit prohibition
    g=DATA["groups"]["ANNEX_XXXVII"]
    p=_prefix_hit(code,g["prefixes"])
    if p:
        hits.append({"status":"DUAL USE LV","group":"ANNEX XXXVII","rule_code":p,"description":g["message"]})

    # dedup
    out=[]; seen=set()
    for h in hits:
        k=(h["group"],h["rule_code"])
        if k not in seen:
            seen.add(k); out.append(h)
    return {"hits":out,"technical_review":technical}
