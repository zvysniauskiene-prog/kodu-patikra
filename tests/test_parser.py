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
