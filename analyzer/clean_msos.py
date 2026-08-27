import json
from pathlib import Path

path = Path("data/component_learning.json")
if path.exists():
    data = json.loads(path.read_text(encoding="utf-8"))
    cleaned = {
        k: v for k, v in data.items() 
        if "mso" not in k.lower() and "_x0000_" not in k.lower()
    }
    path.write_text(json.dumps(cleaned, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Removed {len(data) - len(cleaned)} junk MS Word patterns!")