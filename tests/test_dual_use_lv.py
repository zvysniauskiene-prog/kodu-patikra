
from kodu_patikra.dual_use_lv import check_dual_use_lv

def statuses(code, desc=""):
    return check_dual_use_lv(code, desc)

def test_vii_b_candidate():
    r=statuses("8471800000","USB audio interface")
    assert any(x["group"]=="ANNEX VII PART B" for x in r["hits"])
    assert any(x["group"]=="ANNEX VII PART A" for x in r["technical_review"])

def test_xxxvii_direct():
    r=statuses("8421230000","fuel filter for internal combustion engine")
    assert any(x["group"]=="ANNEX XXXVII" for x in r["hits"])

def test_xxxvii_3403():
    r=statuses("3403990000","lubricating preparation")
    assert any(x["group"]=="ANNEX XXXVII" for x in r["hits"])

def test_xi_part_a_needs_description():
    r=statuses("8807300000","generic part")
    assert r["technical_review"]

def test_xi_part_a_aircraft():
    r=statuses("8807300000","aircraft part")
    assert any(x["group"]=="ANNEX XI PART A" for x in r["hits"])

def test_xi_ex_27101983_wrong_use():
    r=statuses("2710198300","hydraulic oil for industrial press")
    assert not any(x["group"]=="ANNEX XI EX" for x in r["hits"])
    assert r["technical_review"]

def test_xi_ex_27101983_aircraft_use():
    r=statuses("2710198300","hydraulic oil for aircraft Chapter 88")
    assert any(x["group"]=="ANNEX XI EX" for x in r["hits"])

def test_annex_xx():
    r=statuses("2710127000","spirit type jet fuel")
    assert any(x["group"]=="ANNEX XX" for x in r["hits"])
