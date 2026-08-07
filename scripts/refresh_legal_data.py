from kodu_patikra.legal_sources import refresh_metadata
import json
print(json.dumps(refresh_metadata(), ensure_ascii=False, indent=2))
