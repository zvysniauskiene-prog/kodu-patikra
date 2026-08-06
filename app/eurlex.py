import hashlib
from datetime import datetime, timezone
import requests
from bs4 import BeautifulSoup
from .db import connect

HEADERS = {"User-Agent": "CN-Sankciju-Tikrintuvas/1.0 (public compliance checker)"}


def eurlex_url(celex: str, language: str = "LT") -> str:
    return f"https://eur-lex.europa.eu/legal-content/{language}/TXT/HTML/?uri=CELEX:{celex}"


def fetch_document_hash(celex: str, language: str = "LT") -> tuple[str, str]:
    url = eurlex_url(celex, language)
    response = requests.get(url, headers=HEADERS, timeout=40)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = " ".join(soup.get_text(" ", strip=True).split())
    if len(text) < 500:
        raise RuntimeError("EUR-Lex grąžino per mažai teksto; tikrinkite CELEX arba prieigą")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return digest, url


def check_all_sources() -> list[dict]:
    now = datetime.now(timezone.utc).isoformat()
    events = []
    with connect() as con:
        sources = con.execute("SELECT * FROM eurlex_sources ORDER BY celex").fetchall()
        for src in sources:
            try:
                new_hash, url = fetch_document_hash(src["celex"], src["language"])
                changed = bool(src["last_hash"] and src["last_hash"] != new_hash)
                if changed:
                    con.execute(
                        "INSERT INTO eurlex_changes(celex,old_hash,new_hash,url) VALUES(?,?,?,?)",
                        (src["celex"], src["last_hash"], new_hash, url),
                    )
                con.execute(
                    """UPDATE eurlex_sources SET last_hash=?,last_checked_at=?,last_changed_at=CASE WHEN ? THEN ? ELSE last_changed_at END,
                       current_url=?,status=? WHERE celex=?""",
                    (new_hash, now, int(changed), now, url, "changed" if changed else "ok", src["celex"]),
                )
                events.append({"celex": src["celex"], "changed": changed, "url": url, "status": "ok"})
            except Exception as exc:
                con.execute(
                    "UPDATE eurlex_sources SET last_checked_at=?,status=? WHERE celex=?",
                    (now, f"error: {exc}", src["celex"]),
                )
                events.append({"celex": src["celex"], "changed": False, "status": "error", "error": str(exc)})
    return events
