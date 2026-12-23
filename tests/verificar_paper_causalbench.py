"""The figures of preprint/causalbench.tex are the ones the audit and the leaderboard give."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))
import audit_shortcuts as old  # noqa: E402
import nexus_v31 as v31  # noqa: E402
from run_evals import sha256_text  # noqa: E402

TEX = (ROOT / "preprint" / "causalbench.tex").read_text(encoding="utf-8")
AUDIT = json.loads((ROOT / "benchmark" / "audit_v3_report.json").read_text(encoding="utf-8"))
assert (ROOT / "preprint" / "NEXUS-CausalBench_Paper.pdf").stat().st_size > 50_000

# Table 2, in order. tests/verificar_nexus_v31.py checks the audit itself.
ROWS = ["T1 options only: learned table", "T1 surface features: learned table",
        "T2 options only: decoy arithmetic", "T2 options only: learned table",
        "T2 confounded estimate + 'U' rule", "T2 surface features: learned table",
        "T2 local view: learned table",
        "T3 options only: largest set", "T3 drop descendants, take largest",
        "T3 adjust for direct common causes", "T3 surface features: learned table",
        "T3 local view: learned table", "T3 block every path, ignoring colliders",
        "T4 copy action seen at same risk", "T4 copy last visible action",
        "T4 surface features: learned table", "T5 options only: learned table"]
table = TEX[TEX.index(r"\label{tab:audit}"):]
table = re.sub(r"\\textbf\{([\d.]+)\}", r"\1", table[:table.index(r"\end{table}")])
shown = [tuple(map(float, m)) for m in re.findall(r"& ([\d.]+) & ([\d.]+) \\\\", table)]
want = [(AUDIT["v3"]["attacks"][k], AUDIT["v3.1"]["attacks"][k]) for k in ROWS]
want.append((AUDIT["v3"]["public_overlap"]["T3"], AUDIT["v3.1"]["public_overlap"]["T3"]))
assert shown == want, [x for x in zip(shown, want) if x[0] != x[1]]

# Earlier releases and pilots.
v20 = old.load("causal_bench_v2_500.jsonl")
assert old.l3_undetermined(v20) == 19 and "at least 19 of 100 items" in TEX
lb = json.loads((ROOT / "benchmark" / "leaderboard.json").read_text(encoding="utf-8"))
runs = lb["v2"]["modelos"] + lb["v2_2"]["modelos"]
drops = [100 * m["canary_drop"]["drop"] for m in runs]
assert "$%.1f$ to $+%.1f$" % (min(drops), max(drops)) in TEX
assert not any(m["canary_drop"]["distinguishable"] for m in runs)
events = [m["por_nivel"]["4"] for m in lb["v2"]["modelos"]]
assert "scored %d of %d" % (sum(e["correct"] for e in events), sum(e["n"] for e in events)) in TEX
missing = [m["missing_responses"] for m in runs if m["missing_responses"]]
assert "%d of 50 items in one pilot and %d of 50" % tuple(missing) in TEX
for path in v31.PUBLIC_FILES.values():
    assert sha256_text(path.read_text(encoding="utf-8"))[:16] in TEX, path.name
print("PAPER CAUSALBENCH: PASS", len(shown), "rows")
