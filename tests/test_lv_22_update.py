from kodu_patikra.dual_use_lv import check_dual_use_lv, DATA
from kodu_patikra.engine import check_code

X_CODES = {
    "84141081", "84186900", "84194000", "84195020", "84195080",
    "84196000", "84198910", "84198998", "84213915", "84213925",
    "84213935", "84213985", "84798997",
}
VII_B_NEW = {"853229", "284920", "284990"}
XXXVII_NEW = {
    "730424", "730611", "840219", "841181", "841182", "841360",
    "841381", "841480", "841780",
}

def x_review(result):
    return [row for row in result["technical_review"] if row.get("group") == "ANNEX X EX"]

def test_all_13_x_ex_codes_review_at_cn_and_taric_length():
    assert {row["prefix"] for row in DATA["annex_x"]} == X_CODES
    for code in X_CODES:
        for value in (code, code + "90"):
            r = check_code(value)
            assert not r["non_dual"], value
            assert any(row["rule_code"] == code for row in x_review(r)), value
            assert not any(row.get("group") == "ANNEX X EX" for row in r["hits"]), value

def test_x_ice_maker_not_automatically_forbidden_by_x():
    r = check_code("8418690000", "Hoshizaki IM-65PE ice cube maker")
    assert len(x_review(r)) == 1
    assert "LNG" in x_review(r)[0]["control_text"]
    assert not any(row.get("group") == "ANNEX X EX" for row in r["hits"])

def test_x_overlapping_xxxvii_preserves_both():
    r = check_code("8419899800")
    assert r["primary_status"] == "DUAL USE LV"
    assert any(h.get("group") == "ANNEX XXXVII" for h in r["hits"])
    assert "Deasfaltizavimo" in x_review(check_code("8479899700"))[0]["control_text"]
    assert len(x_review(r)) == 1 and "Visbrekingo" in x_review(r)[0]["control_text"]

def test_x_sibling_not_matched_and_short_code_warns():
    assert not x_review(check_code("8414108900"))
    assert any("patikslinkite" in row["message"] for row in x_review(check_code("841869")))

def test_vii_b_complete_and_new_codes():
    assert len(DATA["annex_vii_part_b"]) == 116
    for code in set(DATA["annex_vii_part_b"]) | VII_B_NEW:
        assert any(h.get("group") == "ANNEX VII PART B" for h in check_dual_use_lv(code)["hits"]), code
    # The historic correlation included this code but the supplied current
    # legal list does not. Do not retain it as an automatic direct B match.
    assert not any(h.get("group") == "ANNEX VII PART B" for h in check_dual_use_lv("8484600000")["hits"])

def test_new_annex_xxxvii_codes():
    assert len(DATA["annex_xxxvii"]) == 51
    for code in XXXVII_NEW:
        for value in (code, code + "9090"):
            assert any(h.get("group") == "ANNEX XXXVII" for h in check_dual_use_lv(value)["hits"]), value

def test_x_multiple_scope_rows_preserved():
    rules = {r["prefix"]: r["scope"] for r in DATA["annex_x"]}
    assert len(rules["84198998"]) == 19
    assert len(rules["84213935"]) == 2
    assert len(rules["84213985"]) == 2
    assert len(rules["84213925"]) == 1
