from kodu_patikra.annex_vii import load_annex_vii, classify_annex_vii
from kodu_patikra.engine import check_code


def test_full_annex_has_both_parts():
    rows = load_annex_vii()
    parts = {r["part"] for r in rows}
    assert parts == {"A", "B"}
    assert len(rows) >= 1400


def test_part_a_requires_control_text_review():
    r = classify_annex_vii("85423111")
    assert any(x["group"] == "ANNEX VII PART A" for x in r["technical_review"])


def test_part_b_direct_dual_use_lv():
    r = check_code("8541100000", "diode")
    assert any(x["status"] == "DUAL USE LV" and x.get("group") == "ANNEX VII PART B" for x in r["hits"])


def test_7kp_bundled_dataset():
    r = check_code("8471300010", "portable computer")
    assert any(x["status"] == "7KP" for x in r["hits"])
