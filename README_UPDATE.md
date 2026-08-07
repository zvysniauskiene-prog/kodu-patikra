
# KODU PATIKRA — MANUFACTURERS + LOGIN UPDATE

## Ką šis paketas taiso

1. MANUFACTURERS nebėra keli testiniai kodai.
2. Naudojamas pilnas Reglamento 833/2014 XXIII priedo snapshotas:
   - 2025/2033, VIII priedas: XXIII priedas pakeistas pilnai.
   - 2026/506, VII priedas: į XXIII įrašyti papildomi kodai.
3. Hierarchinis prefix tikrinimas:
   - XXIII įrašas `25` reiškia, kad `250220`, `25059000` ir visi kiti 25 skyriaus kodai yra MANUFACTURERS.
4. `Ex` taisyklės:
   - Ex 8471: 847180 ir 84717098 neįtraukiami.
   - Ex 8421: vandens ir gėrimų filtravimo įranga neįtraukiama; todėl 842121 vandens filtravimo sistema nėra MANUFACTURERS.
   - Ex 4011: 40113000 neįtraukiamas.
   - Ex 8514: 85141910 neįtraukiamas.
   - Ex 2932: 293220 neįtraukiamas.
   - Ex 4015: 401512 neįtraukiamas.
   - kitos aprašymo sąlygos pažymimos / vertinamos pagal produkto aprašymą.
5. Login:
   - programa be prisijungimo neatsidaro;
   - slaptažodis GitHub'e nelaikomas;
   - sesija 8 val.;
   - po 8 blogų bandymų 15 min. blokavimas tam IP.

## Kaip įkelti į GitHub

Šio ZIP failus kopijuokite į esamo repo šaknį, leidžiant pakeisti:
- `webapp.py`
- `Dockerfile`
- `kodu_patikra/engine.py`

Naujai pridėkite:
- `kodu_patikra/manufacturers.py`
- `kodu_patikra/auth.py`
- `data/manufacturers_rules.json`
- `templates/login.html`
- `scripts/generate_password_hash.py`
- `tests/test_manufacturers.py`

NEIŠTRINKITE savo esamų:
- `kodu_patikra/document_parser.py`
- `templates/index.html`
- `static/`
- pilnų `dual_use_lv.csv`, `dual_use_lt.csv`, `7kp.csv`, `annex_vii_full.csv`, jei jau įkelti.

## Render Environment

Pridėkite:
APP_USERNAME = zarina
APP_PASSWORD_HASH = <scrypt hash>
SECRET_KEY = <ilga atsitiktinė reikšmė>

Hash:
python scripts/generate_password_hash.py

SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(48))"

Po GitHub commit:
Render -> Manual Deploy -> Deploy latest commit

## Kritiniai testiniai rezultatai

- 250220 -> MANUFACTURERS
- 25059000 -> MANUFACTURERS
- 851821 -> MANUFACTURERS
- 8530800000 -> MANUFACTURERS
- 8543709099 -> MANUFACTURERS (+ jūsų 7KP taisyklė)
- 84223000 -> MANUFACTURERS
- 8471609050 -> MANUFACTURERS
- 8471800000 -> NE MANUFACTURERS pagal XXIII Ex 8471
- 8421210009 vandens filtravimo sistema -> NE MANUFACTURERS pagal XXIII Ex 8421
- 401693 -> MANUFACTURERS (po 2026/506 visas 4016)
- 731824 -> MANUFACTURERS (po 2026/506 visas 7318)

Pastaba: šiame atnaujinime MANUFACTURERS bazė yra fiksuota 2026-08-07 teisinei būsenai.
Vėlesni EUR-Lex pakeitimai turi būti perkelti į `manufacturers_rules.json`.
