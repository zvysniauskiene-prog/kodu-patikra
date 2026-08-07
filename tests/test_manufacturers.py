
from kodu_patikra.manufacturers import check_manufacturers

def yes(code, desc=""):
    assert check_manufacturers(code, desc).get("matched") is True

def no(code, desc=""):
    assert check_manufacturers(code, desc).get("matched") is False

def test_chapter_25_matches():
    yes("250220")
    yes("2502200000")
    yes("25059000")

def test_audio_electronics():
    yes("851821")
    yes("8518220090")
    yes("8519814150")
    yes("8530800000")
    yes("8543709099")

def test_842230():
    yes("84223000")

def test_ex_8471():
    yes("8471609050")
    no("8471800000")
    no("8471709800")

def test_ex_8421_water():
    no("8421210009", "Water filtration system TURBONET")
    no("8421220000", "Beverage filtering machinery")

def test_2026_additions():
    yes("29310000")
    no("2932200000")
    yes("40070000")
    no("4015120000")
    yes("4016930000")  # remains covered by newly inserted broad heading 4016
    yes("7318240000")  # remains covered by newly inserted broad heading 7318
    yes("82090000")
    yes("83110000")
    yes("8701959000")
