# CN kodų sankcijų tikrintuvas – pagrindinis variantas

Viešai internete diegiama FastAPI sistema, skirta pirminei CN kodų patikrai.

## Teisinė bazė
Sistemoje įrašytas 2026-08-06 teisinių šaltinių momentinis sąrašas: Reglamento (ES) Nr. 833/2014 konsoliduota redakcija 2026-07-17, pakeitimas 2026/1848, 20–12 sankcijų paketų aktai ir 2026/506 klaidų ištaisymas. EUR-Lex dokumentai stebimi pagal CELEX; pasikeitus turiniui taisyklės neperrašomos automatiškai, o sukuriamas peržiūros signalas.

## Paleidimas
```bash
cp .env.example .env
docker build -t cn-checker .
docker run --env-file .env -p 8000:8000 cn-checker
```
Atidarykite http://localhost:8000.

## Viešas diegimas
Paruoštas `render.yaml`. GitHub saugyklą prijunkite prie Render kaip Blueprint. Viešai sistemai būtina pakeisti `ADMIN_TOKEN`, naudoti nuolatinį diską arba PostgreSQL ir įjungti atsargines kopijas.

## Taisyklių duomenys
`data/rules.csv` turi tik pradinę demonstracinę struktūrą. Teisiškai patikimam darbui administratorius privalo importuoti pilnus patvirtintus DUAL USE LV, MANUFACTURERS, DUAL USE LT ir 7KP sąrašus bei jų `ex` apimtį. Sistema sąmoningai nekuria sankcijų taisyklių vien iš EUR-Lex teksto be žmogaus patvirtinimo.
