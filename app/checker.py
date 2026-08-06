from .db import connect, normalize_cn

SEVERITY = {"NON_DUAL": 0, "7KP": 1, "MANUFACTURERS": 2, "DUAL_USE_LT": 3, "DUAL_USE_LV": 4}
ROUTE_RU_BY = {"RU", "BY", "RU_BY"}


def check_code(raw_cn: str, description: str = "", destination: str = "", route: str = "") -> dict:
    cn = normalize_cn(raw_cn)
    destination = (destination or "").strip().upper()
    route = (route or "").strip().upper()
    with connect() as con:
        rules = con.execute(
            """SELECT * FROM rules WHERE active=1 AND (
                (match_type='exact' AND cn_pattern=?) OR
                (match_type='prefix' AND ? LIKE cn_pattern || '%')
            ) ORDER BY priority DESC, LENGTH(cn_pattern) DESC""", (cn, cn)
        ).fetchall()
    matches = [dict(r) for r in rules]
    if not matches:
        return _result(cn, "NON_DUAL", "NON DUAL", "papildomų sankcinių veiksmų pagal įkeltus sąrašus nerasta", "", False, [], description, destination, route)

    winner = max(matches, key=lambda r: (SEVERITY.get(r["result_code"], 1), r["priority"], len(r["cn_pattern"])))
    needs_review = any(bool(r["requires_technical_review"]) for r in matches)
    action = winner["description"]
    if winner["result_code"] == "DUAL_USE_LV" and route not in ROUTE_RU_BY:
        action = "kodas pažymėtas DUAL USE LV; draudimas aktualus pasirinkus tranzitą per RU/BY"
        needs_review = True
    return _result(cn, winner["result_code"], winner["label"], action, winner["legal_basis"] or "", needs_review, matches, description, destination, route)


def _result(cn, status, label, description, legal_basis, technical_review, matches, input_description, destination, route):
    return {
        "cn": cn, "status": status, "label": label, "description": description,
        "legal_basis": legal_basis, "technical_review": technical_review,
        "matches": matches, "input_description": input_description,
        "destination": destination, "route": route,
        "legal_snapshot": "Reglamentas (ES) Nr. 833/2014: konsoliduota redakcija 2026-07-17; stebimas pakeitimas 2026/1848",
        "disclaimer": "Automatinė pirminė patikra pagal patvirtintus sistemos sąrašus. „ex“ kodams, VII priedo prekėms ir išimtims būtinas techninis bei teisinis vertinimas."
    }
