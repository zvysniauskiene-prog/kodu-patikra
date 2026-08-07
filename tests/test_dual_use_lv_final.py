
from kodu_patikra.dual_use_lv import check_dual_use_lv

def groups(code, desc=""):
    return {x["group"] for x in check_dual_use_lv(code, desc)["hits"]}

def test_vii_b_direct_854110():
    assert "ANNEX VII PART B" in groups("854110")

def test_vii_b_direct_854121():
    assert "ANNEX VII PART B" in groups("854121")

def test_vii_b_direct_847180():
    assert "ANNEX VII PART B" in groups("8471800000")

def test_xxxvii_842123():
    assert "ANNEX XXXVII" in groups("8421230000")

def test_xxxvii_3403():
    assert "ANNEX XXXVII" in groups("3403990000")

def test_xx_jet_fuel():
    assert "ANNEX XX" in groups("2710127000", "spirit type jet fuel")

def test_xi_part_a_needs_aircraft_context():
    r = check_dual_use_lv("8801000000", "generic balloon product")
    assert "ANNEX XI PART A" not in {x["group"] for x in r["hits"]}
    assert any(x["group"] == "ANNEX XI PART A" for x in r["technical_review"])

def test_xi_part_a_aircraft():
    assert "ANNEX XI PART A" in groups("8802000000", "aircraft and spacecraft parts")

def test_xi_ex_27101983_wrong_use():
    r = check_dual_use_lv("2710198300", "hydraulic oil for industrial press")
    assert "ANNEX XI EX" not in {x["group"] for x in r["hits"]}
    assert any(x["group"] == "ANNEX XI EX" for x in r["technical_review"])

def test_xi_ex_27101983_aircraft_use():
    assert "ANNEX XI EX" in groups("2710198300", "hydraulic oil for aircraft Chapter 88")

def test_xi_ex_851779_antennas():
    assert "ANNEX XI EX" in groups("8517790000", "other parts related to antennas and aerials")
