"""Verify the committed WASM asset, the explorer integration and a Node execution."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WASM = ROOT / "docs" / "assets" / "nexus_core.wasm"
SHA = ROOT / "docs" / "assets" / "nexus_core.wasm.sha256"
assert WASM.exists(), "missing docs/assets/nexus_core.wasm"
raw = WASM.read_bytes()
assert raw[:4] == b"\x00asm", "bad wasm magic"
assert 10_000 < len(raw) < 5 * 1024 * 1024, len(raw)
assert SHA.exists(), "missing wasm sha256 manifest"
want = SHA.read_text(encoding="utf-8").strip().split()[0]
got = hashlib.sha256(raw).hexdigest()
assert want == got, (want, got)

# Explorer embeds the live WASM tab and never fabricates a JS fallback trajectory.
html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
assert 'id="v4"' in html and 'id="wCrisis"' in html and "nexus_core.wasm" in html
assert "WASM unavailable" in html and "No fabricated fallback data is shown" in html
assert len(html.encode("utf-8")) < 260_000

node = shutil.which("node")
assert node, "node not found (needed to execute the wasm self-test)"
r = subprocess.run([node, str(ROOT / "scripts" / "wasm_selftest.mjs"), str(WASM)],
                   cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0, (r.returncode, r.stdout[-500:], r.stderr[-500:])
m = re.search(r"WASM SELFTEST: PASS (\{.*\})", r.stdout)
assert m, r.stdout[-500:]
rep = json.loads(m.group(1))
assert rep["crises"] == 6 and len(rep["checks"]) == 6
assert all(c["divergence"] > 0 for c in rep["checks"])

# The build script's --check mode must agree with the committed asset.
r2 = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_wasm.py"), "--check"],
                    cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r2.returncode == 0 and "WASM ASSET: OK" in r2.stdout, (r2.stdout, r2.stderr)
print("WASM LIVE WORLD: PASS", {"bytes": len(raw), "sha256": got[:16], "crises": rep["crises"],
                                "max_divergence": max(c["divergence"] for c in rep["checks"])})
