"""The figures of preprint/causalbench.tex are the ones the audit and the leaderboard give."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))
import audit_shortcuts as old  # noqa: E402
import model_report as mr  # noqa: E402
import nexus_v31 as v31  # noqa: E402
from run_evals import load_jsonl, sha256_text  # noqa: E402

TEX = (ROOT / "preprint" / "causalbench.tex").read_text(encoding="utf-8")
AUDIT = json.loads((ROOT / "benchmark" / "audit_v3_report.json").read_text(encoding="utf-8"))
PDF = ROOT / "preprint" / "NEXUS-CausalBench_Paper.pdf"
assert PDF.stat().st_size > 50_000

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

# Table of the local models: one row per model, prompt and language. Track 5 was run apart.
LOCAL = json.loads((ROOT / "benchmark" / "local_models_report.json").read_text(encoding="utf-8"))
NAMES = {"gemma-3-4b-it-Q4_K_M": "Gemma 3 4B", "Qwen3-4B-Instruct-2507-Q4_K_M": "Qwen3 4B",
         "Llama-3.2-3B-Instruct-Q4_K_M": "Llama 3.2 3B"}
rows = {(NAMES[model], {"direct": "letter"}.get(mode, mode), lang): [str(x).replace("-", "--") for x in row]
        for (model, mode, lang), row in mr.table(LOCAL).items()}
assert all(res["n"] == 100 for run in LOCAL["runs"] for res in run["tracks"].values())
table = TEX[TEX.index(r"\label{tab:models}"):]
table = table[:table.index(r"\end{table}")]
shown_models = re.findall(r"^(\w.*?) & (letter|steps) & (es|en) & (.*?) \\\\$", table, flags=re.M)
assert {tuple(r[:3]): r[3].split(" & ") for r in shown_models} == rows, (shown_models, rows)
base = {k: v["correct"] for t in LOCAL["reference"].values() for k, v in t.items()}
for label, key in (("Adjust for the direct common causes", "direct common causes"),
                   ("Block every path, ignore colliders", "ignores colliders"), ("Copy the last visible action", "last visible action")):
    assert re.search(re.escape(label) + r"\}[ &]+%d " % base[key], table), label

# Figures of the text that come from the same report.
full = [r for r in LOCAL["runs"] if "2" in r["tracks"]]
abstain = [r["tracks"]["2"]["picks_rule_when_wrong"]["abstain"] for r in full if r["mode"] == "direct"]
assert {a["n"] for a in abstain} == {75}
assert "%d to %d of the 75 items" % (min(a["correct"] for a in abstain), max(a["correct"] for a in abstain)) in TEX
adjusted = [r["tracks"]["2"]["needs_adjustment"]["correct"] for r in full]
assert "answer between %d and %d of them" % (min(adjusted), max(adjusted)) in TEX
assert max(r["tracks"]["3"]["correct"] for r in full if "3" in r["tracks"]) < base["direct common causes"]
decide = {r["model"][:5]: r["tracks"]["5"]["experiments_decide"] for r in LOCAL["runs"] if "5" in r["tracks"]}
assert "answer in %d items, and it gives that answer in %d of them" % (decide["Llama"]["n"], decide["Llama"]["correct"]) in TEX
assert "do so in only %d items" % decide["gemma"]["n"] in TEX
holm, steps = 0.0, sorted(LOCAL["step_by_step"], key=lambda p: p["mcnemar_p"])
significant = []
for i, p in enumerate(steps):
    holm = max(holm, p["mcnemar_p"] * (len(steps) - i))
    if holm < 0.05:
        significant.append((p["model"][:5], p["track"]))
        assert "$p=%s$" % p["mcnemar_p"] in TEX
assert significant == [("Llama", 2), ("gemma", 1)] and len(steps) == 9 and "only two of our nine comparisons" in TEX
qwen = load_jsonl(mr.TRACES / "qwen3-4b_en_steps.jsonl")
assert "with %d cut, and it abstains in %d of the %d that it finished" % (
    sum(t["answer_status"] == "truncated" for t in qwen), sum(t["got"] == "not_enough_information" for t in qwen),
    sum(t["got"] is not None for t in qwen)) in TEX
langs = {p["model"][:5]: p for p in LOCAL["languages"]}
assert "$p=%.2f$ and $p=%.2f$" % (langs["gemma"]["mcnemar_p"], langs["Llama"]["mcnemar_p"]) in TEX
assert "in %d and %d of the 400 questions" % tuple(400 - langs[m]["same_option"] for m in ("gemma", "Llama")) in TEX

# The PDF is the one of this text. LaTeX once compiled an old copy without a warning.
if shutil.which("pdftotext"):
    pdf = subprocess.run(["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True, check=True).stdout
    lines = {" ".join(line.replace("\u2013", "--").split()) for line in pdf.splitlines()}
    for key, row in rows.items():
        assert " ".join([*key, *row]) in lines, ("not in the PDF", key, row)
print("PAPER CAUSALBENCH: PASS", len(shown), "audit rows and", len(rows), "model rows")
