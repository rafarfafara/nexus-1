"""Integrations with Inspect AI, lm-eval and HELM. Each part that needs a framework runs only if it is installed."""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "integrations"), str(ROOT / "integrations" / "lm_eval_nexus")]
import nexus_common as nc  # noqa: E402
import utils  # noqa: E402

rows = nc.items("en")
assert len(rows) == 500 and len(nc.items("es", (2,))) == 100
for r in rows:
    k = r["choices"].index(r["answer"])
    assert nc.is_right("Because...\nAnswer: %s" % "ABCD"[k], r["choices"], r["answer"])
    assert not nc.is_right("Because...\nAnswer: %s" % "ABCD"[(k + 1) % 4], r["choices"], r["answer"])
got = [utils.process_results(r, ["Answer: " + r["answer_letter"] if i % 2 else "I do not know"]) for i, r in enumerate(rows[:400])]
assert sum(g["acc"] for g in got) == 200 and utils.mean_of_track([g["track_2"] for g in got]) == 0.5
text = (ROOT / "integrations" / "lm_eval_nexus" / "nexus_causalbench.yaml").read_text(encoding="utf-8")
for name in ("utils.load", "utils.process_results", "utils.mean_of_track"):
    assert "!function " + name in text and callable(getattr(utils, name.split(".")[1]))

ran = []
if importlib.util.find_spec("inspect_ai"):
    from inspect_ai import eval as run
    from inspect_ai.model import ModelOutput, ModelUsage, get_model
    from inspect_nexus import nexus_causalbench
    outputs = []
    for r in nc.items("en", (5,))[:3]:  # each item: one probe, then the right letter
        probe = {"tool": "run_probe_experiment", "arguments": {"universe_id": r["ground_truth"]["universe_id"], "variable": r["choices"][0].split(" + ")[0], "value": 0.2}}
        outputs += [json.dumps(probe), "Answer: " + r["answer_letter"]]
    outputs = [ModelOutput.from_content("m", t) for t in outputs]
    for o in outputs:
        o.usage = ModelUsage(input_tokens=1, output_tokens=1, total_tokens=2)  # so that nothing is downloaded to count them
    with tempfile.TemporaryDirectory() as tmp:
        log = run(nexus_causalbench(tracks="5"), model=get_model("mockllm/model", custom_outputs=outputs), limit=3, max_samples=1, display="none", log_dir=tmp)[0]
        assert log.status == "success", log.error and log.error.message
        for s in log.samples:
            score = s.scores["nexus_scorer"]
            assert score.value == "C" and score.metadata["probe_calls"] == 1, score
    ran.append("inspect")
if importlib.util.find_spec("lm_eval"):
    from lm_eval.tasks import TaskManager
    assert "nexus_causalbench" in TaskManager(include_path=str(ROOT / "integrations" / "lm_eval_nexus")).all_tasks
    ran.append("lm-eval")
if importlib.util.find_spec("helm"):
    import helm_nexus
    assert len(helm_nexus.NexusScenario(track=3).get_instances("")) == 100
    ran.append("helm")
print("INTEGRATIONS: PASS, frameworks:", ran or "none installed")
