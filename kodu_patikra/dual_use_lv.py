
import json
import re
from pathlib import Path

DATA = json.loads(
    (Path(__file__).resolve().parent.parent / "data" / "dual_use_lv_rules.json")
    .read_text(encoding="utf-8")
)

def norm(value):
    return re.sub(r"\D", "", value or "")

def best_prefix(code, prefixes):
    matches = [p for p in prefixes if code.startswith(norm(p))]
    return max(matches, key=len) if matches else None

def contains_any(text, words):
    t = (text or "").lower()
    return any(w.lower() in t for w in words)

def satisfies_groups(text, groups):
    # Every group must have at least one matching keyword.
    return all(contains_any(text, group) for group in groups)

def check_dual_use_lv(code, description=""):
    code = norm(code)
    description = description or ""
    hits = []
    review = []

    # 1) ANNEX VII PART B — DIRECT
    p = best_prefix(code, DATA["annex_vii_part_b"])
    if p:
        hits.append({
            "status": "DUAL USE LV",
            "group": "ANNEX VII PART B",
            "rule_code": p,
            "description": "DUAL USE LV – VII priedo B dalis – tranzitas per RU draudžiamas"
        })

    # 2) ANNEX XI PART A — chapter 88 only if actually aircraft/spacecraft/parts thereof
    xi = DATA["annex_xi"]
    if code.startswith(norm(xi["part_a_prefix"])):
        if contains_any(description, xi["part_a_keywords"]):
            hits.append({
                "status": "DUAL USE LV",
                "group": "ANNEX XI PART A",
                "rule_code": "88",
                "description": "DUAL USE LV – XI priedo A dalis (Aircraft, spacecraft, and parts thereof) – tranzitas per RU draudžiamas"
            })
        else:
            review.append({
                "group": "ANNEX XI PART A",
                "rule_code": "88",
                "message": "KN 88 yra XI priedo A dalyje, tačiau DUAL USE LV taikoma tik jei prekė faktiškai yra Aircraft, spacecraft, and parts thereof."
            })

    # 3) ANNEX XI normal/direct codes
    p = best_prefix(code, xi["normal"])
    if p:
        hits.append({
            "status": "DUAL USE LV",
            "group": "ANNEX XI",
            "rule_code": p,
            "description": "DUAL USE LV – XI priedas – tranzitas per RU draudžiamas"
        })

    # 4) ANNEX XI ex entries
    for rule in xi["ex"]:
        if not code.startswith(norm(rule["prefix"])):
            continue
        if satisfies_groups(description, rule.get("required_all_groups", [])):
            hits.append({
                "status": "DUAL USE LV",
                "group": "ANNEX XI EX",
                "rule_code": rule["prefix"],
                "description": f'DUAL USE LV – {rule["note"]} – tranzitas per RU draudžiamas'
            })
        else:
            review.append({
                "group": "ANNEX XI EX",
                "rule_code": rule["prefix"],
                "message": f'XI priedo ex pozicija. Reikia patikrinti paskirtį/aprašymą: {rule["note"]}'
            })

    # 5) ANNEX XX — DIRECT
    p = best_prefix(code, DATA["annex_xx"])
    if p:
        hits.append({
            "status": "DUAL USE LV",
            "group": "ANNEX XX",
            "rule_code": p,
            "description": "DUAL USE LV – XX priedas – tranzitas per RU draudžiamas"
        })

    # 6) ANNEX XXXVII — DIRECT
    p = best_prefix(code, DATA["annex_xxxvii"])
    if p:
        hits.append({
            "status": "DUAL USE LV",
            "group": "ANNEX XXXVII",
            "rule_code": p,
            "description": "DUAL USE LV – XXXVII priedas / 3k str. 1a d. – tranzitas per RU draudžiamas"
        })

    # deduplicate
    dedup = []
    seen = set()
    for h in hits:
        key = (h["group"], h["rule_code"])
        if key not in seen:
            seen.add(key)
            dedup.append(h)

    return {"hits": dedup, "technical_review": review}
