import csv
import io
import re
from pathlib import Path

from docx import Document
from openpyxl import load_workbook
from PIL import Image
from pypdf import PdfReader
import pytesseract

CN_RE = re.compile(r"(?<!\d)(\d(?:[\s.\-]?\d){3,9})(?!\d)")


def _rows_from_text(text: str) -> list[dict]:
    rows, seen = [], set()
    for line in text.splitlines():
        for match in CN_RE.findall(line):
            cn = "".join(ch for ch in match if ch.isdigit())
            if 4 <= len(cn) <= 10 and cn not in seen:
                seen.add(cn)
                rows.append({"cn": cn, "description": line.strip()[:1000]})
    return rows


def parse_upload(filename: str, content: bytes) -> list[dict]:
    suffix = Path(filename or "").suffix.lower()
    if suffix == ".xlsx":
        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        ws = wb.active
        values = list(ws.iter_rows(values_only=True))
        if not values:
            return []
        headers = [str(v or "").strip().lower() for v in values[0]]
        cn_idx = headers.index("cn") if "cn" in headers else 0
        desc_idx = headers.index("description") if "description" in headers else (1 if len(headers) > 1 else None)
        return [{"cn": str(r[cn_idx] or ""), "description": str(r[desc_idx] or "") if desc_idx is not None and len(r) > desc_idx else ""} for r in values[1:] if r and len(r) > cn_idx and r[cn_idx] is not None]
    if suffix == ".csv":
        text = content.decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(text)))
        return [{"cn": r.get("cn", ""), "description": r.get("description", "")} for r in rows]
    if suffix == ".pdf":
        reader = PdfReader(io.BytesIO(content))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        return _rows_from_text(text)
    if suffix == ".docx":
        doc = Document(io.BytesIO(content))
        chunks = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            chunks.extend(" | ".join(cell.text for cell in row.cells) for row in table.rows)
        return _rows_from_text("\n".join(chunks))
    if suffix in {".jpg", ".jpeg", ".png"}:
        image = Image.open(io.BytesIO(content))
        text = pytesseract.image_to_string(image, lang="eng")
        return _rows_from_text(text)
    raise ValueError("Palaikomi formatai: CSV, XLSX, PDF, DOCX, JPG, JPEG ir PNG")
