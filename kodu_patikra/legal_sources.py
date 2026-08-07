\
import json
import re
from datetime import datetime, timezone
from pathlib import Path
import requests
from bs4 import BeautifulSoup

from .config import DATA_DIR, CACHE_DIR

SEED = json.loads((DATA_DIR / "rules_seed.json").read_text(encoding="utf-8"))

def fetch(url: str) -> str:
    headers = {"User-Agent":"KoduPatikra/2.0 compliance-review"}
    r = requests.get(url, headers=headers, timeout=40)
    r.raise_for_status()
    return r.text

def refresh_metadata():
    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "sources": [],
        "warnings": []
    }
    for source in SEED["legal_sources"]:
        item = dict(source)
        try:
            html = fetch(source["url"])
            soup = BeautifulSoup(html, "html.parser")
            text = soup.get_text(" ", strip=True)
            item["ok"] = True
            item["title_detected"] = (soup.title.get_text(" ", strip=True) if soup.title else "")[:250]
            # Detect regulation/CELEX references and amendment indicators.
            item["mentions_annex_xxiii"] = bool(re.search(r"Annex\s+XXIII|XXIII\s+pried", text, re.I))
            item["mentions_annex_vii"] = bool(re.search(r"Annex\s+VII|VII\s+pried", text, re.I))
            item["mentions_annex_xxxvii"] = bool(re.search(r"Annex\s+XXXVII|XXXVII\s+pried", text, re.I))
            # Store official text snapshot for audit.
            celex = source.get("celex","source")
            (CACHE_DIR / f"{celex}.html").write_text(html, encoding="utf-8")
        except Exception as e:
            item["ok"] = False
            item["error"] = str(e)
            report["warnings"].append(f'{source["name"]}: {e}')
        report["sources"].append(item)
    (CACHE_DIR / "last_refresh.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
