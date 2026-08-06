# Proverka kodov Zarina – CN kodų patikra

Versija 2.0 palaiko vienalaikius statusus: DUAL USE LV, DUAL USE LT, MANUFACTURERS ir 7KP. Masinė patikra priima CSV, XLSX, PDF, DOCX, JPG, JPEG ir PNG.

## Kasdienis atnaujinimas

Kasdien 02:00 UTC tikrinami EUR-Lex dokumentų kontroliniai hash. Jei nustatytas `PROJECT_RULES_API_URL`, taip pat parsisiunčiamas patvirtintas JSON taisyklių rinkinys ir atominiu būdu pakeičiamos taisyklės.

API atsakymo forma: `{"rules":[{"priority":40,"group_name":"DUAL USE LT","match_type":"prefix","cn_pattern":"842230","result_code":"DUAL_USE_LT","label":"DUAL USE LT","description":"...","legal_basis":"...","requires_technical_review":true,"active":true,"source_id":"LT512","source_version":"2025-12-29"}]}`.

Svarbu: privatus ChatGPT projektas nėra tiesioginis viešas API šaltinis. Reikia publikuoti patvirtintą taisyklių endpointą (pvz., GitHub raw JSON, Supabase, jūsų FastAPI ar kitas autentifikuotas URL) ir Render aplinkoje įrašyti `PROJECT_RULES_API_URL` bei, jei reikia, `PROJECT_RULES_API_TOKEN`.
