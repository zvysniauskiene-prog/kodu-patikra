\
import csv
import io
import json
import re
import unicodedata
from pathlib import Path
from typing import List, Dict, Tuple

from pypdf import PdfReader
from docx import Document
from openpyxl import load_workbook

from .config import DATA_DIR

CUSTOMS_TERMS = json.loads((DATA_DIR / "customs_terms.json").read_text(encoding="utf-8"))
NEGATIVE_TERMS = json.loads((DATA_DIR / "negative_terms.json").read_text(encoding="utf-8"))
ALL_TERMS = sorted({x for values in CUSTOMS_TERMS.values() for x in values}, key=len, reverse=True)

def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()

FOLDED_TERMS = [(fold(t), t) for t in ALL_TERMS]
FOLDED_NEG = [fold(x) for x in NEGATIVE_TERMS]

CODE_RE = re.compile(r"(?<!\d)(\d{2,4}(?:[\s.\-/]?\d{2}){1,4})(?!\d)")

def normalize_code(raw: str) -> str:
    return re.sub(r"\D", "", raw or "")

def is_customs_label(text: str) -> Tuple[bool, str]:
    f = fold(text)
    for term_folded, original in FOLDED_TERMS:
        if term_folded in f:
            return True, original
    return False, ""

def is_negative_label(text: str) -> bool:
    f = fold(text)
    return any(n in f for n in FOLDED_NEG)

def _code_candidates(text: str, *, table_mode: bool = False) -> List[Tuple[str, str]]:
    """Return plausible customs-code candidates from one text row.

    Normal labelled fields may contain 4-14 digits because some countries use
    extended tariff codes.  In a table detected by a customs-code header we are
    stricter: prefer 8/10/12/14-digit values so quantity, item and invoice
    numbers are not accidentally treated as tariff codes.
    """
    candidates = []
    for m in CODE_RE.finditer(text or ""):
        code = normalize_code(m.group(1))
        if table_mode:
            if len(code) not in {6, 8, 10, 12, 14}:
                continue
        elif not (4 <= len(code) <= 14):
            continue
        candidates.append((code, (text or "").strip()))
    if table_mode:
        candidates.sort(key=lambda item: (len(item[0]) not in {8, 10}, -len(item[0])))
    return candidates


def _looks_like_table_header(line: str) -> Tuple[bool, str]:
    """Recognise headings such as 'Tariff No.' / 'Custom Code' in PDF text."""
    ok, label = is_customs_label(line)
    if not ok:
        return False, ""
    # A real table header often also contains negative words such as Quantity,
    # Item No. and Price. The explicit customs label takes precedence here.
    f = fold(line)
    table_words = ("description", "item", "quantity", "origin", "unit price", "amount", "price")
    return any(word in f for word in table_words), label


def _extract_from_lines(lines: List[str]) -> List[Dict]:
    out = []
    table_mode_until = -1
    table_label = ""

    for i, line in enumerate(lines):
        is_header, header_label = _looks_like_table_header(line)
        if is_header:
            # PDF table extraction normally keeps subsequent table rows together.
            # Scan a generous window; blank/non-row lines naturally produce no hit.
            table_mode_until = i + 250
            table_label = header_label
            continue

        ok, label = is_customs_label(line)
        if ok and not is_negative_label(line):
            candidates = _code_candidates(line)
            if not candidates and i + 1 < len(lines):
                candidates = _code_candidates(lines[i + 1])
            for code, value_line in candidates:
                desc_parts = []
                for j in range(max(0, i - 2), min(len(lines), i + 2)):
                    txt = lines[j].strip()
                    if txt and txt != line and not is_negative_label(txt):
                        desc_parts.append(txt)
                out.append({
                    "code": code,
                    "raw": value_line,
                    "label": label,
                    "description": " | ".join(desc_parts)[:1200],
                    "source_line": i + 1,
                    "detection_method": "labelled-field",
                })
            continue

        # Table rows do not repeat the 'Tariff No.' heading. Once that heading is
        # seen, inspect each following row and take the most plausible CN/HS code.
        if i <= table_mode_until and table_label:
            candidates = _code_candidates(line, table_mode=True)
            if candidates:
                code, value_line = candidates[0]
                out.append({
                    "code": code,
                    "raw": value_line,
                    "label": table_label,
                    "description": line.strip()[:1200],
                    "source_line": i + 1,
                    "detection_method": "table-column",
                })

    seen, dedup = set(), []
    for item in out:
        k = (item["code"], item["description"])
        if k not in seen:
            seen.add(k)
            dedup.append(item)
    return dedup

def parse_text(text: str) -> List[Dict]:
    return _extract_from_lines(text.splitlines())

def extract_pdf(data: bytes) -> str:
    """Extract PDF text and OCR embedded page images when text is missing.

    Many supplier invoices are ordinary text PDFs, but scanned invoices often
    contain only images.  We first use pypdf text extraction; if a page has
    almost no text, any embedded images are passed through the same local OCR
    engine used for JPG/PNG uploads.
    """
    reader = PdfReader(io.BytesIO(data))
    chunks = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        chunks.append(page_text)
        if len(page_text.strip()) >= 20:
            continue
        try:
            for image in page.images:
                ocr_text = extract_image(image.data)
                if ocr_text.strip():
                    chunks.append(ocr_text)
        except Exception:
            # OCR is a best-effort fallback; a malformed embedded image must not
            # prevent text-based pages in the same PDF from being processed.
            pass
    return "\n".join(chunks)

def extract_docx(data: bytes) -> str:
    bio = io.BytesIO(data)
    doc = Document(bio)
    rows = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            rows.append(" | ".join(c.text for c in row.cells))
    return "\n".join(rows)

def extract_xlsx(data: bytes) -> List[Dict]:
    wb = load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    found = []
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        # Detect customs-code columns from first 25 rows.
        code_cols = {}
        for r_idx, row in enumerate(rows[:25]):
            for c_idx, val in enumerate(row):
                if val is None: continue
                ok, label = is_customs_label(str(val))
                if ok and not is_negative_label(str(val)):
                    code_cols[c_idx] = (label, r_idx)
        for c_idx, (label, header_row) in code_cols.items():
            for r_idx in range(header_row + 1, len(rows)):
                row = rows[r_idx]
                if c_idx >= len(row) or row[c_idx] is None:
                    continue
                raw = str(row[c_idx])
                code = normalize_code(raw)
                if not (4 <= len(code) <= 14):
                    continue
                # Pull description from nearest non-code cells in same row.
                desc = " | ".join(str(v) for j, v in enumerate(row) if v not in (None, "") and j != c_idx)[:1200]
                found.append({"code": code, "raw": raw, "label": label, "description": desc, "source_line": r_idx + 1})
    return found

def _decode_text(data: bytes) -> str:
    """Decode common office-export text encodings without failing hard."""
    for encoding in ("utf-8-sig", "utf-16", "cp1257", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            pass
    return data.decode("utf-8", errors="replace")

def extract_csv(data: bytes) -> List[Dict]:
    text = _decode_text(data)
    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        reader = csv.reader(io.StringIO(text), dialect)
    except csv.Error:
        reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        return []
    found = []
    code_cols = {}
    for r_idx, row in enumerate(rows[:20]):
        for c_idx, val in enumerate(row):
            ok, label = is_customs_label(str(val))
            if ok and not is_negative_label(str(val)):
                code_cols[c_idx] = (label, r_idx)
    for c_idx, (label, header_row) in code_cols.items():
        for r_idx in range(header_row+1, len(rows)):
            row = rows[r_idx]
            if c_idx >= len(row): continue
            raw = row[c_idx]
            code = normalize_code(raw)
            if 4 <= len(code) <= 14:
                desc = " | ".join(v for j,v in enumerate(row) if j != c_idx and v)[:1200]
                found.append({"code": code, "raw": raw, "label": label, "description": desc, "source_line": r_idx+1})
    return found

def extract_image(data: bytes) -> str:
    # Optional OCR for image-only documents. RapidOCR runs locally; no API key required.
    try:
        from rapidocr_onnxruntime import RapidOCR
        import numpy as np
        from PIL import Image
        engine = RapidOCR()
        img = Image.open(io.BytesIO(data)).convert("RGB")
        result, _ = engine(np.array(img))
        if not result:
            return ""
        return "\n".join(x[1] for x in result)
    except Exception:
        return ""

def parse_document(filename: str, data: bytes) -> List[Dict]:
    if not data:
        raise ValueError("Įkeltas failas yra tuščias.")
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        text = extract_pdf(data)
        items = parse_text(text)
        return items
    if ext == ".docx":
        return parse_text(extract_docx(data))
    if ext in {".xlsx", ".xlsm"}:
        return extract_xlsx(data)
    if ext == ".csv":
        return extract_csv(data)
    if ext in {".png",".jpg",".jpeg",".webp"}:
        return parse_text(extract_image(data))
    if ext in {".txt"}:
        return parse_text(_decode_text(data))
    raise ValueError(f"Nepalaikomas failo formatas: {ext}")
