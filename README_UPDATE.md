
# Kodų patikra — MANUFACTURERS taisyklių atnaujinimas BE LOGIN

Šis paketas skirtas dabartinei veikiančiai `kodu-patikra` programai.
Jis **neprideda prisijungimo**, nekeičia vartotojų, slaptažodžių ar Render Environment.

## Ką įkelti į esamą GitHub repo

Leiskite pakeisti / pridėkite šiuos failus:

- `data/manufacturers_rules.json`
- `kodu_patikra/manufacturers.py`
- `kodu_patikra/engine.py`
- `tests/test_manufacturers.py`

**Nekeiskite** savo dabartinių:
- `webapp.py`
- `Dockerfile`
- `templates/`
- `static/`
- `kodu_patikra/document_parser.py`

Taip programa liks vieša kaip dabar, tik gaus atnaujintą MANUFACTURERS logiką.

## Kas pataisyta

- XXIII priedo kodai tikrinami hierarchiškai.
- Jei XXIII priede yra visas skyrius `25`, tai visi `25...` kodai laikomi MANUFACTURERS.
  Pavyzdžiai:
  - `250220` → MANUFACTURERS
  - `2502200000` → MANUFACTURERS
  - `25059000` → MANUFACTURERS
- Visa `26` grupė taip pat tikrinama kaip skyriaus lygio prefiksas.
- Įtraukti XXIII priedo kodai pagal 2025/2033 ir 2026/506 pakeitimus.
- Įdėtos `ex` taisyklės ir išimtys, kad programa aklai nežymėtų viso prefikso.

## Kritiniai rezultatai

- `250220` → MANUFACTURERS
- `25059000` → MANUFACTURERS
- `851821` → MANUFACTURERS
- `8518220090` → MANUFACTURERS
- `8519814150` → MANUFACTURERS
- `8530800000` → MANUFACTURERS
- `8543709099` → MANUFACTURERS (+ atskirai jūsų 7KP taisyklė)
- `84223000` → MANUFACTURERS
- `8471609050` → MANUFACTURERS
- `8471800000` → NE MANUFACTURERS pagal XXIII `Ex 8471`
- `8471709800` → NE MANUFACTURERS pagal XXIII `Ex 8471`
- `8421210009` vandens filtravimo įranga → NE MANUFACTURERS pagal XXIII `Ex 8421`
- `4016930000` → MANUFACTURERS
- `7318240000` → MANUFACTURERS

## Diegimas

1. Išarchyvuokite ZIP.
2. GitHub repo įkelkite tik aukščiau išvardytus failus.
3. `Commit changes`.
4. Render paprastai persidiegs automatiškai.
5. Jei ne: `Manual Deploy` → `Deploy latest commit`.

Prisijungimo apsauga šiame pakete specialiai neįtraukta.
