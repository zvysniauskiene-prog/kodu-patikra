
from kodu_patikra.code_match import code_matches
from kodu_patikra.dual_use_lt import check_dual_use_lt

def lt_codes(code):
    return {x["rule_code"] for x in check_dual_use_lt(code)}

def test_271019_is_lt():
    assert "271019" in lt_codes("271019")
    assert "271019" in lt_codes("2710198400")

def test_current_lt_list_core():
    assert "3818" in lt_codes("3818")
    assert "8421" in lt_codes("8421210009")
    assert "8481" in lt_codes("848120")
    assert "851810" in lt_codes("8518100000")
    assert "8524" in lt_codes("85240000")
    assert "8528" in lt_codes("85280000")

def test_trailing_zero_equivalence():
    assert code_matches("3818","381800","prefix")
    assert code_matches("8548","854800","prefix")
    assert code_matches("84314","8431400","prefix")
    assert code_matches("381800","3818","prefix")

def test_not_arbitrary_shortening():
    assert not code_matches("381","381800","prefix")
    assert not code_matches("2710","271019","prefix")
    assert not code_matches("8431","8431400","prefix")
