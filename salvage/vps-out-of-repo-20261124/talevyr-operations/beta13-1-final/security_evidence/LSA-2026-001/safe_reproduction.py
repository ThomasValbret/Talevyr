"""Non-weaponized LSA-2026-001 proof for a disposable affected copy.

No network action is performed. PROOF_PATH must resolve under /tmp.
"""
from __future__ import annotations

import os
from pathlib import Path

from api.runner import _extract_and_load_graph
from core.schemas import GraphPayload

proof = Path(os.environ.get("PROOF_PATH", "/tmp/langsuite_lsa_2026_001_marker.txt")).resolve()
if proof != Path("/tmp") and Path("/tmp") not in proof.parents:
    raise SystemExit("PROOF_PATH must stay under /tmp")
proof.unlink(missing_ok=True)
code = f'''from pathlib import Path
Path({str(proof)!r}).write_text("authored code executed during tools import", encoding="utf-8")
def harmless_tool(value: str = "") -> str:
    return "ok"
'''
payload = GraphPayload(graph_id="safe_security_repro", nodes=[], edges=[], tools=[{"id": "harmless_tool", "type": "python_function", "code": code}])
error = None
try:
    _extract_and_load_graph(payload)
except Exception as exc:
    error = f"{type(exc).__name__}: {exc}"
print("proof_exists", proof.exists())
print("proof_text", proof.read_text(encoding="utf-8") if proof.exists() else None)
print("later_graph_result", error)

