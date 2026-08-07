
# DUAL USE LV taisyklių pataisa

Pagrindas: vartotojo failas `Dual use LV_Uzdraustas tranzitas_20 sankciju paketas(1).pdf`.

## Taisyklės

### VII priedo B dalis
Visi ten esantys KN kodai yra DUAL USE LV kandidatai.
Tačiau CN koreliacija turi būti sutikrinta su konkrečiu `Control text`.
Jei prekė atitinka Control text:
`DUAL USE LV – tranzitas per RU draudžiamas`.

### XI priedas
- Part A: KN `88`, bet tik prekėms, kurios faktiškai yra `Aircraft, spacecraft, and parts thereof`.
- Part B/C/D normalūs kodai: DUAL USE LV tiesiogiai.
- `ex` kodai: privaloma tikrinti aprašymo/paskirties ribą.
  - ex 2710 19 83 tik hydraulic oils for usage in vehicles of Chapter 88.
  - ex 2710 19 99 tik oils for use in aviation.
  - ex 6813 20 00 tik brake discs/pads for aircraft.
  - ex 8517 79 00 tik other parts related to aerials.

### XX priedas
Visi XX priedo jet fuel / additive kodai -> DUAL USE LV.

### XXXVII priedas
Visi XXXVII priedo kodai -> DUAL USE LV tiesiogiai.
Failo darbo versijoje įtrauktas ir `3403`.

## Diegimas
Į GitHub pridėkite:
- `data/dual_use_lv_rules.json`
- `kodu_patikra/dual_use_lv.py`
- `tests/test_dual_use_lv.py`

Tada pagal `ENGINE_INTEGRATION.txt` papildykite dabartinį `kodu_patikra/engine.py`.
