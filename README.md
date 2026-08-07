# Kodų patikra — atnaujinta versija

GitHub/Render paruošta muitinės kodų patikros programa.

## Kas pakeista

- „Masinė patikra“ pakeista į **„Patikrinimas pagal dokumentą“**.
- Dokumentuose **nebeieškoma visų skaičių**.
- Tikrinamos tik reikšmės, susietos su muitinės klasifikavimo laukais:
  HS Code, Harmonized Code, Commodity Code, CN Code, TARIC, HTS, TN VED / ТН ВЭД,
  GTİP, Zolltarifnummer, Code douanier, Código arancelario, Codice doganale,
  Kod CN, Prekės kodas, Douanecode ir kt.
- Ignoruojami SKU, Material No., Article, Invoice No., datos, kiekiai, kainos ir pan.
- Kodai normalizuojami: `8543.70.9099` → `8543709099`.
- Kiekvienas kodas tikrinamas nepriklausomai pagal:
  **DUAL USE LV, DUAL USE LT, MANUFACTURERS, 7KP**.
- **NON DUAL** tik jei visos keturios patikros neigiamos.
- VII priedo koreliacija nėra automatinė DUAL USE LV žyma:
  reikia tikrinti **Control text** ir konkrečios prekės parametrus.
- 8543709099 pavyzdys:
  - DJ Controller → MANUFACTURERS + 7KP; VII Control text reikia vertinti, bet automatinio DUAL USE LV nėra.
  - Pulse amplifier, atitinkantis X.A.I.003.d → DUAL USE LV + kitos taikomos žymos.
- EUR-Lex metaduomenų atnaujinimo mechanizmas ir audito cache.

## Aktualūs teisės šaltiniai, įrašyti į programą

2026-08-07 būsenai:
- Regulation (EU) No 833/2014; EUR-Lex viešai rodoma konsoliduota versija 2026-04-24.
- Council Regulation (EU) 2026/506 (23-04-2026).
- Council Regulation (EU) 2026/1805 (16-07-2026).
- Council Regulation (EU) 2026/1848 (23-07-2026).
- Regulation (EU) 2021/821; EUR-Lex current consolidated version shown as 15-11-2025.

**Svarbu:** po konsoliduotos 833/2014 versijos datos priimti pakeitimai turi būti vertinami atskirai,
kol jie integruojami į naują konsoliduotą redakciją.

## Diegimas į GitHub

1. Išarchyvuokite ZIP.
2. Įkelkite visus failus į GitHub repository.
3. Į `data/` įkelkite pilnas įmonės patvirtintas lenteles:
   - `dual_use_lv.csv`
   - `dual_use_lt.csv`
   - `manufacturers.csv`
   - `7kp.csv`
   - jei turite — pilną VII koreliaciją.
4. Commit + push.

## Render

Jei senas Render servisas jau prijungtas prie GitHub:
- po push jis persikurs automatiškai, jei įjungtas Auto Deploy;
- kitu atveju Render → Manual Deploy → Deploy latest commit.

Naujam servisui pakanka `render.yaml`.

## Lokalūs testai

```bash
pip install -r requirements.txt
pytest -q
python app.py
```

## EUR-Lex patikra

```bash
python scripts/refresh_legal_data.py
```

Arba HTTP:
`POST /admin/refresh-legal`

Produkcijoje rekomenduojama nustatyti `ADMIN_TOKEN`.

## Teisinio duomenų sluoksnio pastaba

Programos logika ir parseris yra pilnai atnaujinti pagal sutartas darbo taisykles.
Kad kodų bazė būtų 100% pilna, į `data/` būtina įkelti pilnus įmonės naudojamus DUAL USE LV,
DUAL USE LT ir 7KP sąrašus. Seed faile yra patvirtintos taisyklės ir pagrindiniai testiniai atvejai.
Tai sąmoninga apsauga nuo to, kad nepilnas automatiškai ištrauktas teisinis sąrašas būtų pateikiamas kaip pilnas.
