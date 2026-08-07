\
from kodu_patikra.engine import check_code

def statuses(r):
    return {x["status"] for x in r["hits"]}

def test_851821_manufacturers():
    assert "MANUFACTURERS" in statuses(check_code("851821"))

def test_853080_manufacturers():
    assert "MANUFACTURERS" in statuses(check_code("8530800000"))

def test_842230_manufacturers():
    assert "MANUFACTURERS" in statuses(check_code("84223000"))

def test_854370_dj_not_auto_dual_use_lv():
    r = check_code("8543709099", "DJ Controller with party lights and speakers")
    assert "MANUFACTURERS" in statuses(r)
    assert "7KP" in statuses(r)
    assert "DUAL USE LV" not in statuses(r)
    assert r["technical_review"]

def test_854370_pulse_amplifier_dual_use_lv():
    r = check_code("8543709099", "Pulse amplifier for laboratory electronic system")
    assert "DUAL USE LV" in statuses(r)
    assert "MANUFACTURERS" in statuses(r)
