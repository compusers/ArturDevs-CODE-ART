"""Evidence gate: versioned status, never automatic stable promotion."""
import json
from pathlib import Path
from studio.contract import VERSION

def evaluate():
    matrix=json.loads(Path(__file__).with_name("acceptance.json").read_text(encoding="utf-8"))
    if matrix["version"]!=VERSION:raise ValueError("Studio acceptance version mismatch")
    pending=[name for name,row in matrix["criteria"].items() if row.get("status")!="passed"]
    return {"version":VERSION,"passed":len(matrix["criteria"])-len(pending),
            "pending":pending,"stable_approved":matrix.get("stable_approved") is True and not pending}
