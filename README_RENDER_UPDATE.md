
# KODU PATIKRA — FINAL DUAL USE LV UPDATE FOR RENDER

Šis paketas yra BE LOGIN ir nekeičia `webapp.py`, `Dockerfile`, `templates` ar `static`.

## Į GitHub pakeiskite tik:

- `data/dual_use_lv_rules.json`
- `kodu_patikra/dual_use_lv.py`
- `kodu_patikra/engine.py`
- `tests/test_dual_use_lv_final.py`

MANUFACTURERS failai turi likti dabartiniai:
- `data/manufacturers_rules.json`
- `kodu_patikra/manufacturers.py`

## Teisinga DUAL USE LV logika

### VII priedo B dalis
Tiesioginiame B dalies KN sąraše esantis kodas -> DUAL USE LV.
Pvz.:
- 854110 -> DUAL USE LV
- 854121 -> DUAL USE LV
- 847180 -> DUAL USE LV

Jei tas pats kodas yra XXIII priede:
DUAL USE LV + MANUFACTURERS.
Pagrindinis statusas = DUAL USE LV.

### XI priedas
- Part A `88`: tik jei prekė realiai Aircraft, spacecraft, and parts thereof.
- normalūs B/C/D kodai: tiesiogiai DUAL USE LV.
- `ex` kodai: tik kai prekės aprašymas/paskirtis atitinka `ex` tekstą.

### XX priedas
Visi įtraukti kodai -> DUAL USE LV.

### XXXVII priedas
Visi įtraukti kodai -> DUAL USE LV.
Į bazę įtrauktas ir 3403 pagal vartotojo pateiktą darbo failą.

### Atskira VII koreliacijos lentelė
Ji yra tik papildoma Control text techninė patikra ir negali panaikinti
tiesioginės VII priedo B dalies žymos.

## Diegimas į Render

1. Išarchyvuokite ZIP.
2. GitHub repo įkelkite 4 aukščiau nurodytus failus.
3. Commit changes.
4. Render Auto Deploy turėtų paleisti naują build.
5. Jei nepasileidžia:
   `Manual Deploy` -> `Deploy latest commit`.

Po deploy testuokite:
- 854110 -> DUAL USE LV + MANUFACTURERS
- 854121 -> DUAL USE LV + MANUFACTURERS
- 8471800000 -> DUAL USE LV
- 8421230000 -> DUAL USE LV
- 3403990000 -> DUAL USE LV
