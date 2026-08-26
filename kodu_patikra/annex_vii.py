"""Annex VII A+B correlation lookup.

Part A is a CN-to-control correlation aid: a CN match requires verification
against the control text. Part B is a direct CN list in the supplied
correlation table and is surfaced as a direct DUAL USE LV hit.
"""
import csv
from functools import lru_cache
from pathlib import Path

from .code_match import code_matches, norm

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "annex_vii_full.csv"


@lru_cache(maxsize=1)
def load_annex_vii():
    if not DATA_FILE.exists():
        return []
    with DATA_FILE.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def lookup_annex_vii(code):
    code = norm(code)
    matches = []
    for row in load_annex_vii():
        rcode = row.get("cn_code", "")
        mode = (row.get("match") or "prefix").lower()
        if rcode and code_matches(code, rcode, mode):
            matches.append(row)
    return matches


def _confirmed_part_a_match(row, description):
    """Only automate Part A where the project has an explicitly confirmed test.

    Other Part A CN correlations remain technical-review candidates because CN
    correlation alone cannot establish that the controlled technical parameters
    are met.
    """
    text = (description or "").lower()
    control_code = row.get("control_code", "")
    if control_code == "X.A.I.003.d":
        return "pulse amplifier" in text or "pulse amplifiers" in text
    return False


def classify_annex_vii(code, description=""):
    hits, review = [], []
    for row in lookup_annex_vii(code):
        part = (row.get("part") or "").upper()
        base = {
            "rule_code": row.get("cn_code", ""),
            "category": row.get("category", ""),
            "control_code": row.get("control_code", ""),
            "control_text": row.get("control_text", ""),
            "cn_text": row.get("cn_text", ""),
            "date": row.get("date", ""),
        }
        if part == "B":
            hits.append({
                **base,
                "status": "DUAL USE LV",
                "group": "ANNEX VII PART B",
                "description": "DUAL USE LV – VII priedo B dalis – tranzitas per RU draudžiamas",
            })
        elif part == "A":
            if _confirmed_part_a_match(row, description):
                hits.append({
                    **base,
                    "status": "DUAL USE LV",
                    "group": "ANNEX VII PART A",
                    "description": "DUAL USE LV – VII priedo A dalies Control text atitikimas – tranzitas per RU draudžiamas",
                })
            else:
                review.append({
                    **base,
                    "group": "ANNEX VII PART A",
                    "message": "VII priedo A dalies koreliacija – CN sutapimas yra atrankos signalas; būtina patikrinti Control text.",
                })
    return {"hits": hits, "technical_review": review}
