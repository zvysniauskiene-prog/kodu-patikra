# Legal data folder

The application separates **program logic** from **legal datasets**.

## Important
The bundled seed is intentionally conservative. It contains rules and examples confirmed in the working instructions, but it is not a substitute for the complete current Annex lists.

For production, add/import the company-maintained datasets here:

- `annex_vii_full.csv` — columns: `cn_code,part,category,control_code,control_text`
- `dual_use_lv.csv` — explicit transit-prohibited code/prefix records
- `dual_use_lt.csv` — Lithuanian national controlled list
- `manufacturers.csv` — Annex XXIII CN codes/prefixes (including `ex` metadata)
- `7kp.csv` — internal 7KP list

CSV minimum columns:
`code,status,match,description,source,ex_flag`

`match` may be `exact` or `prefix`.

The app can also refresh EUR-Lex metadata and download official legal texts using:
`python scripts/refresh_legal_data.py`

Legal changes detected by automation must be reviewed before replacing production code lists.
