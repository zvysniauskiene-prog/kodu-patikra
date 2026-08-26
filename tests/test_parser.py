\
from kodu_patikra.document_parser import parse_text

def test_only_customs_labeled_numbers():
    text = """
Invoice No.: 92034241
Material No.: 8543709099
Commodity Code : 8543.70.9099
Quantity: 12
Customer No.: 104271
"""
    out = parse_text(text)
    codes = [x["code"] for x in out]
    assert codes == ["8543709099"]

def test_multilingual_labels():
    text = """
Zolltarifnummer: 8518 21 00
Code douanier: 8530.80.00
Prekės kodas: 8422 30 00
GTİP: 8421.21.00.00.00
"""
    codes = {x["code"] for x in parse_text(text)}
    assert "85182100" in codes
    assert "85308000" in codes
    assert "84223000" in codes
    assert "842121000000" in codes

def test_csv_semicolon_bytes():
    from kodu_patikra.document_parser import parse_document
    data = "Prekės kodas;Aprašymas\n8543.70.9099;Pulse amplifier\n".encode("utf-8")
    out = parse_document("sample.csv", data)
    assert out[0]["code"] == "8543709099"
    assert "Pulse amplifier" in out[0]["description"]

def test_txt_bytes():
    from kodu_patikra.document_parser import parse_document
    out = parse_document("sample.txt", "CN Code: 8518 21 00\nSpeaker".encode("utf-8"))
    assert out[0]["code"] == "85182100"

def test_xlsx_bytes():
    import io
    from openpyxl import Workbook
    from kodu_patikra.document_parser import parse_document
    wb = Workbook(); ws = wb.active
    ws.append(["CN Code", "Description"]); ws.append(["8422.30.00", "packing machinery"])
    bio=io.BytesIO(); wb.save(bio)
    out=parse_document("sample.xlsx", bio.getvalue())
    assert out[0]["code"] == "84223000"

def test_custom_code_same_line_format():
    from kodu_patikra.document_parser import parse_text
    text = "15 PX WITH 15 RO, 9014 KG NET/9479 KG GROSS\n48102930 CUSTOM CODE"
    out = parse_text(text)
    assert [x["code"] for x in out] == ["48102930"]
    assert out[0]["label"].lower() == "custom code"
    assert out[0]["detection_method"] == "labelled-field"


def test_tariff_no_pdf_table_format():
    from kodu_patikra.document_parser import parse_text
    text = """
Quantity Item No. Tariff No. Description Origin Unit Price Line Amount
18 11225 32082010 2K Clear coat matt 1 L / 2:1 EU 9,46 170,28
8 12227 32089091 HS Hardener standard 2,5 L EU 21,71 173,68
6 12994 39119019 Hardener for 499 Express primer 900ml EU 8,73 52,38
24 13225 38140090 Uni Thinner 1 L EU 3,76 90,24
"""
    out = parse_text(text)
    codes = [x["code"] for x in out]
    assert codes == ["32082010", "32089091", "39119019", "38140090"]
    assert all(x["label"].lower().startswith("tariff no") for x in out)
    assert all(x["detection_method"] == "table-column" for x in out)

def test_empty_upload_has_clear_error():
    import pytest
    from kodu_patikra.document_parser import parse_document
    with pytest.raises(ValueError, match="tuščias"):
        parse_document("sample.pdf", b"")
