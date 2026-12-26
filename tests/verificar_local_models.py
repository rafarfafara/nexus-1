"""The published report on local models follows from their public traces."""
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))
import model_report as mr  # noqa: E402
import nexus_v31 as v31  # noqa: E402
from run_evals import ModelText, canon, load_jsonl, read_answer, sha256_text  # noqa: E402

items = {r["id"]: r for path in v31.PUBLIC_FILES.values() for r in load_jsonl(path)}
files = sorted(mr.TRACES.glob("*.jsonl"))
assert files
chosen = {}  # (question, condition) -> {model: option}
for path in files:
    traces = load_jsonl(path)
    assert len({t["id"] for t in traces}) == len(traces) and len({t["model"] for t in traces}) == 1, path.name
    levels = {t["nivel"] for t in traces}
    lang = items[traces[0]["id"]].get("lang")
    whole = {i for i, r in items.items() if r["nivel"] in levels and r.get("lang") == lang}
    assert {t["id"] for t in traces} == whole, (path.name, "not every item of its tracks")
    for t in traces:
        item = items[t["id"]]
        assert t["answer"] == item["answer"] and t["prompt_sha256"] == sha256_text(item["prompt"]), t["id"]
        assert t["trace_sha256"] == sha256_text(canon({k: v for k, v in t.items() if k != "trace_sha256"})), t["id"]
        assert t["response_sha256"] == sha256_text(t["raw_response"] or ""), t["id"]
        if t["nivel"] != 5:
            text = ModelText.of(t["raw_response"], t.get("finish_reason"))
            assert t["got"] == read_answer(text, item["choices"])["answer"], t["id"]
        assert t["correct"] == (t["got"] == item["answer"]), t["id"]
        model = t["model"].removesuffix(mr.STEPS)
        chosen.setdefault((t["id"], t["model"] == model), {})[model] = t["got"]

# One model saved under two names. It happened once, when two runs shared a server: different
# models chose the same option in 50% of the questions, and the mislabelled file in 90%.
for a, b in itertools.combinations(sorted({m for c in chosen.values() for m in c}), 2):
    same = [c[a] == c[b] for c in chosen.values() if a in c and b in c]
    assert sum(same) < 0.75 * len(same), (a, b, sum(same), len(same))

# Same numbers when computed again, and the rules used as reference are the audited ones.
report = json.loads(mr.REPORT.read_text(encoding="utf-8"))
assert json.loads(json.dumps(mr.run())) == report
assert report["reference"]["3"]["direct common causes"]["correct"] == 31
readme = (mr.TRACES / "README.md").read_text(encoding="utf-8")
for (model, mode, lang), row in mr.table(report).items():
    assert "| `%s` | %s | %s | %s |" % (model, mode, lang, " | ".join(map(str, row))) in readme, (model, mode, lang)
assert mr.mcnemar(0, 0) == 1.0 and mr.mcnemar(0, 6) == 0.0312
print("LOCAL MODELS: PASS", len(files), "trace files")
