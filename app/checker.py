from .db import connect, normalize_cn

ORDER = ["DUAL_USE_LV", "DUAL_USE_LT", "MANUFACTURERS", "7KP"]
ROUTE_RU_BY = {"RU", "BY", "RU_BY"}


def check_code(raw_cn: str, description: str = "", destination: str = "", route: str = "") -> dict:
    cn = normalize_cn(raw_cn)
    destination = (destination or "").strip().upper()
    route = (route or "").strip().upper()
    with connect() as con:
        rows = con.execute(
            """SELECT * FROM rules WHERE active=1 AND (
                (match_type='exact' AND cn_pattern=?) OR
                (match_type='prefix' AND ? LIKE cn_pattern || '%')
            ) ORDER BY priority DESC, LENGTH(cn_pattern) DESC""", (cn, cn)
        ).fetchall()

    matches = [dict(r) for r in rows]
    grouped = {}
    for rule in matches:
        grouped.setdefault(rule["result_code"], rule)

    statuses = []
    for code in ORDER:
        rule = grouped.get(code)
        if not rule:
            continue
        action = rule["description"]
        review = bool(rule["requires_technical_review"])
        applicable = True
        if code == "DUAL_USE_LV" and route and route not in ROUTE_RU_BY:
            action = "Kodas yra DUAL USE LV sąraše; tranzito draudimas aktualus maršrutui per RU/BY."
            review = True
        if code == "DUAL_USE_LT" and route and route != "LT_EXTERNAL":
            action = "Kodas yra DUAL USE LT sąraše; maršruto ribojimas aktualus išvežant per LT išorinį pasienį."
            review = True
        statuses.append({
            "code": code,
            "label": rule["label"],
            "action": action,
            "legal_basis": rule["legal_basis"] or "",
            "technical_review": review,
            "applicable": applicable,
            "rule": rule,
        })

    if not statuses:
        return _result(cn, [], matches, description, destination, route)
    return _result(cn, statuses, matches, description, destination, route)


def _result(cn, statuses, matches, input_description, destination, route):
    non_dual = not statuses
    label = "NON DUAL" if non_dual else " + ".join(s["label"] for s in statuses)
    description = (
        "Pagal šiuo metu patvirtintus ir į sistemą importuotus sąrašus papildomų statusų nenustatyta."
        if non_dual else " | ".join(s["action"] for s in statuses)
    )
    legal_basis = " | ".join(dict.fromkeys(s["legal_basis"] for s in statuses if s["legal_basis"]))
    return {
        "cn": cn,
        "status": "NON_DUAL" if non_dual else "MULTI",
        "label": label,
        "description": description,
        "legal_basis": legal_basis,
        "technical_review": any(s["technical_review"] for s in statuses),
        "statuses": statuses,
        "matches": matches,
        "input_description": input_description,
        "destination": destination,
        "route": route,
        "legal_snapshot": "Reglamentas (ES) Nr. 833/2014 ir Lietuvos nacionalinės kontrolės priemonės; šaltinių būsena tikrinama kasdien.",
        "disclaimer": "Automatinė pirminė patikra. „ex“ kodams, VII priedo kontroliniams tekstams, išimtims ir galutiniam naudojimui būtinas techninis bei teisinis vertinimas.",
    }
