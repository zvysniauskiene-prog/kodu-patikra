# Legal data folder

The application separates **program logic** from **legal datasets**.

Bundled datasets used by the engine:

- `annex_vii_full.csv` — full code-bearing Annex VII correlation imported from the supplied 2024-02-01 table; columns: `cn_code,part,category,control_code,control_text,cn_text,date,match`. Part A is a Control-text screening correlation; Part B is a direct CN list.
- `dual_use_lt_rules.json` — Lithuanian national controls used by the DUAL USE LT checker.
- `dual_use_lv_rules.json` — other DUAL USE LV annex/transit rules outside the bundled VII A+B correlation module.
- `manufacturers_rules.json` — MANUFACTURERS / Annex XXIII rules, including `ex` handling.
- `7kp.csv` — company-approved 7KP rules bundled with this repository.

CSV matching uses `exact` or `prefix`; customs codes are normalized to digits and support omitted terminal-zero equivalence where appropriate.

The app can refresh EUR-Lex metadata using:

`python scripts/refresh_legal_data.py`

Automated legal-source changes must be reviewed before replacing production code lists. Annex VII Part A CN correlation alone does not establish technical control status unless an explicitly confirmed project rule evaluates the Control text.
