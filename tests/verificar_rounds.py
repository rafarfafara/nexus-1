"""Rotating rounds: open, submit, close, verify; and every way of cheating that the commitment should stop."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import leaderboard_rounds as lr  # noqa: E402


def refused(f, *args):
    try:
        f(*args)
    except SystemExit as e:
        return str(e)
    raise AssertionError("it was accepted")


master, other = bytes(range(32)), bytes(32)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    folder = root / "2027-01"
    lr.open_round(folder, master, "en")
    refused(lr.open_round, folder, master, "en")
    rows = lr.read(folder / "questions.jsonl")
    assert len(rows) == 400 and not {"answer", "ground_truth", "is_canary"} & set().union(*rows)
    assert not (folder / "key.json").exists() and "seed" not in (folder / "commitment.json").read_text()
    answers = json.loads(lr.first_valid(master, "2027-01", "en")[1])["answers"]
    letter = {r["id"]: "ABCD"[r["choices"].index(answers[r["id"]])] for r in rows}
    write = lambda name, part: (folder / "submissions" / name).write_text("".join(json.dumps(x) + "\n" for x in part))  # noqa: E731
    write("perfect.jsonl", [{"id": i, "response": "Thinking...\nAnswer: " + x} for i, x in letter.items()])
    write("half.jsonl", [{"id": i, "response": x} for i, x in list(letter.items())[::2]])
    assert "not the committed" in refused(lr.close_round, folder, other)  # another key cannot be published
    assert not (folder / "key.json").exists()
    res = lr.close_round(folder, master)
    assert res["perfect"]["right"] == 400 and res["half"]["right"] == res["half"]["answered"] == 200
    assert lr.check(folder) == res
    page = lr.table(root)
    assert page.index("| perfect | 100.0%") < page.index("| half | 50.0%")
    key = (folder / "key.json").read_text()
    one = next(iter(answers))
    changed = json.loads(key)
    changed["answers"][one] = next(c for c in rows[0]["choices"] if c != answers[one])
    (folder / "key.json").write_text(json.dumps(changed, sort_keys=True, indent=1) + "\n")
    assert "not the committed" in refused(lr.check, folder)
    (folder / "key.json").write_text(key)
    write("bad.jsonl", [{"id": "x", "response": "A"}])
    assert "unknown" in refused(lr.check, folder)
    assert lr.first_valid(master, "2027-02", "en")[0] != (folder / "questions.jsonl").read_text()
print("ROUNDS: PASS")
