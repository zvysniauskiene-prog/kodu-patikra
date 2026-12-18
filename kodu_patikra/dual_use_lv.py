
import json
from pathlib import Path
from .code_match import norm, code_matches
from .annex_vii import classify_annex_vii

DATA = json.loads(
    (Path(__file__).resolve().parent.parent / "data" / "dual_use_lv_rules.json")
    .read_text(encoding="utf-8")
)

def contains_any(text, words):
    t=(text or "").lower()
    return any(w.lower() in t for w in words)

def satisfies_groups(text, groups):
    return all(contains_any(text,g) for g in groups)

def best_match(code, rules):
    hits=[r for r in rules if code_matches(code,r,"prefix")]
    return max(hits,key=lambda x:len(norm(x))) if hits else None

def check_dual_use_lv(code, description=""):
    code=norm(code); description=description or ""
    hits=[]; review=[]

    # VII A+B correlation supplied with the project.
    # Part A -> technical Control text review; Part B -> direct DUAL USE LV.
    vii = classify_annex_vii(code, description)
    hits.extend(vii["hits"])
    review.extend(vii["technical_review"])

    # X: all positions are ex. A code is a candidate, not confirmation of
    # the controlled goods. Always preserve the separate technical review,
    # including when another annex already gives a confirmed status.
    for rule in DATA["annex_x"]:
        prefix = rule["prefix"]
        # Also flag a supplied 4/6-digit parent as incomplete, so an operator
        # can refine it rather than overlook a potentially controlled subcode.
        incomplete = len(code) in {4, 6} and prefix.startswith(code)
        if not (code_matches(code, prefix, "prefix") or incomplete):
            continue
        review.append({
            "group": "ANNEX X EX",
            "rule_code": prefix,
            "control_code": "ex " + prefix,
            "control_text": "; ".join(rule["scope"]),
            "message": (
                "DUAL USE LV – X priedas – reikalinga papildoma patikra. "
                "Papildomas tranzito per Rusiją draudimas taikomas tik X priede "
                "aprašytoms prekėms ir technologijoms. Patikrinkite techninį "
                "aprašymą, paskirtį, maršrutą ir galimas išimtis / leidimus "
                "(833/2014, 3b str.). KN sutapimas savaime nėra draudimo patvirtinimas."
                + (" Pateiktas trumpesnis kodas – patikslinkite 8 skaitmenų KN." if incomplete else "")
            ),
        })

    # XI
    xi=DATA["annex_xi"]
    if code.startswith(norm(xi["part_a_prefix"])):
        if contains_any(description,xi["part_a_keywords"]):
            hits.append({
                "status":"DUAL USE LV","group":"ANNEX XI PART A","rule_code":"88",
                "description":"DUAL USE LV – XI priedo A dalis – tranzitas per RU draudžiamas"
            })
        else:
            review.append({
                "group":"ANNEX XI PART A","rule_code":"88",
                "message":"KN 88 – reikia patvirtinti Aircraft, spacecraft, and parts thereof."
            })

    p=best_match(code,xi["normal"])
    if p:
        hits.append({
            "status":"DUAL USE LV","group":"ANNEX XI","rule_code":p,
            "description":"DUAL USE LV – XI priedas – tranzitas per RU draudžiamas"
        })

    for rule in xi["ex"]:
        if not code_matches(code,rule["prefix"],"prefix"):
            continue
        if satisfies_groups(description,rule.get("required_all_groups",[])):
            hits.append({
                "status":"DUAL USE LV","group":"ANNEX XI EX","rule_code":rule["prefix"],
                "description":f'DUAL USE LV – {rule["note"]} – tranzitas per RU draudžiamas'
            })
        else:
            review.append({
                "group":"ANNEX XI EX","rule_code":rule["prefix"],
                "message":f'XI priedo ex pozicija – reikia paskirties patikros: {rule["note"]}'
            })

    # XX
    p=best_match(code,DATA["annex_xx"])
    if p:
        hits.append({
            "status":"DUAL USE LV","group":"ANNEX XX","rule_code":p,
            "description":"DUAL USE LV – XX priedas – tranzitas per RU draudžiamas"
        })

    # XXXVII
    p=best_match(code,DATA["annex_xxxvii"])
    if p:
        hits.append({
            "status":"DUAL USE LV","group":"ANNEX XXXVII","rule_code":p,
            "description":"DUAL USE LV – XXXVII priedas / 3k str. 1a d. – tranzitas per RU draudžiamas"
        })

    out=[]; seen=set()
    for h in hits:
        k=(h["group"],h["rule_code"])
        if k not in seen:
            seen.add(k); out.append(h)
    return {"hits":out,"technical_review":review}
