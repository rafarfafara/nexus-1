"""The kit for the human baseline: the pages leak no answer, the key is right and the score is counted well."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "human_study"))
sys.path.insert(0, str(ROOT / "benchmark"))
import nexus_v31 as v31  # noqa: E402
import study  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    run = lambda *a: subprocess.run([sys.executable, str(ROOT / "human_study" / "study.py"), *map(str, a)], capture_output=True, text=True, check=True).stdout
    run("build", "--out", tmp, "--forms", 2, "--per-track", 2, "--seed", 5)
    key = json.loads((tmp / "key.json").read_text(encoding="utf-8"))
    pages = sorted(tmp.glob("*.html"))
    assert len(pages) == 2
    rows = {r["id"]: r for r in v31.build_benchmark(5, split="private", lang="en")}
    seen = []
    for page in pages:
        text = page.read_text(encoding="utf-8")
        data = json.loads(re.search(r"const D=(\{.*?\}),\$=", text, re.S).group(1))
        assert len(data["items"]) == 8
        for it in data["items"]:
            assert set(it) == {"id", "text", "choices"} and len(it["choices"]) == 4  # neither the answer nor the track
            row = rows[key["items"][it["id"]]]
            assert it["choices"][key["answers"][it["id"]]] == row["answer"] and row["prompt"].startswith(it["text"]) and it["text"].strip()
            assert key["tracks"][it["id"]] == row["nivel"] and row["id"] not in text
        assert not re.search(r"https?://|fetch\(|XMLHttp|sendBeacon", text)  # works offline and sends nothing
        seen += [it["id"] for it in data["items"]]
    assert len({key["items"][s] for s in seen}) == 16  # no question is in two forms

    # Two people: one is right in everything, the other in the first half.
    for code, right in (("a", 8), ("b", 4)):
        names = seen[:8]
        sheet = {"form": 1, "code": code, "level": 2, "answers": [{"id": q, "choice": (key["answers"][q] + (i >= right)) % 4, "sure": 75, "seconds": 60, "why": ""} for i, q in enumerate(names)]}
        (tmp / (code + ".json")).write_text(json.dumps(sheet), encoding="utf-8")
    res = json.loads(run("score", "--key", tmp / "key.json", tmp / "a.json", tmp / "b.json"))
    assert [p["right"] for p in res["people"]] == [8, 4] and res["mean of people"] == 0.75 and res["people"][0]["minutes"] == 8
    assert sum(t["right"] for t in res["by track"].values()) == 12 and all(t["of"] == 4 for t in res["by track"].values())
    assert res["mean of people, 95% t interval"][0] <= 0.75 <= res["mean of people, 95% t interval"][1]

print("HUMAN STUDY: PASS", len(seen), "questions in", len(pages), "forms")
