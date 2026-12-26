"""Rotating private exams: every round has new questions, a commitment first and the key afterwards.

  open ROUND     write the questions and a commitment to the key. No answer is stored anywhere
  close ROUND    publish the key and the seed, check the commitment, and score the submissions
  verify ROUND   for anyone, without the secret: build the exam again from the published seed and score it again

A round is a folder leaderboard/rounds/ROUND (for example 2027-01):
  questions.jsonl, commitment.json, submissions/NAME.jsonl with {"id", "response"} rows, key.json, results.json

The seed of each round is HMAC-SHA256(master, round). The master is 64 hexadecimal digits in the variable
NEXUS_ROUND_MASTER (`openssl rand -hex 32`), a secret of the organiser. Publishing one round seed reveals
neither the master nor the other rounds. Rounds use Tracks 1 to 4: Track 5 needs the organiser to answer probes.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROUNDS = ROOT / "leaderboard" / "rounds"
sys.path.insert(0, str(ROOT / "benchmark"))
import nexus_v3 as v3  # noqa: E402
import nexus_v31 as v31  # noqa: E402
from generar_examen_v3_privado import EXAM_KEYS, commitment_for, sha_text  # noqa: E402
from run_evals import read_answer, wilson_ci  # noqa: E402

TRACKS = (1, 2, 3, 4)


def round_seed(master, name, attempt):
    return int.from_bytes(hmac.new(master, ("nexus-round|%s|%d" % (name, attempt)).encode(), hashlib.sha256).digest(), "big")


def build(seed, name, lang):
    rows = [r for r in v31.build_benchmark(seed, split="private", lang=lang) if r["nivel"] in TRACKS]
    split = "round-" + name
    exam = "".join(v3.canon({k: r[k] for k in EXAM_KEYS if k in r} | {"split": split}) + "\n" for r in rows)
    key = json.dumps({"round": name, "lang": lang, "seed": str(seed), "answers": {r["id"]: r["answer"] for r in rows}}, sort_keys=True, indent=1) + "\n"
    return exam, key, commitment_for(sha_text(exam), sha_text(key), len(rows), split)


def first_valid(master, name, lang):
    for attempt in range(10):  # about 1 seed in 160 is refused, because it repeats a law of Track 5
        try:
            return build(round_seed(master, name, attempt), name, lang)
        except ValueError:
            continue
    raise SystemExit("no valid seed for this round")


def master_key():
    text = os.environ.get("NEXUS_ROUND_MASTER", "")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", text):
        raise SystemExit("set NEXUS_ROUND_MASTER to 64 hexadecimal digits (openssl rand -hex 32)")
    return bytes.fromhex(text)


def read(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def save(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def generator_commit():
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() or None


def open_round(folder, master, lang):
    if (folder / "questions.jsonl").exists():
        raise SystemExit("round %s is already open" % folder.name)
    exam, _, commitment = first_valid(master, folder.name, lang)
    save(folder / "questions.jsonl", exam)
    save(folder / "commitment.json", json.dumps({"round": folder.name, "lang": lang, "n": exam.count("\n"), "exam_sha256": sha_text(exam),
                                                 "commitment": commitment, "generator": "nexus-v3.1", "code": generator_commit()}, indent=1) + "\n")
    (folder / "submissions").mkdir(exist_ok=True)
    save(folder / "submissions" / "README.md", "One file per model: `NAME.jsonl`, with one row `{\"id\": ..., \"response\": ...}` per question. "
         "`response` is the full text of the model. A missing row counts as wrong.\n")
    return commitment


def score(folder, answers):
    questions, out = {r["id"]: r for r in read(folder / "questions.jsonl")}, {}
    for path in sorted((folder / "submissions").glob("*.jsonl")):
        said = {}
        for r in read(path):
            if r["id"] not in questions or r["id"] in said:
                raise SystemExit("%s: unknown or repeated id %s" % (path.name, r["id"]))
            said[r["id"]] = str(r["response"])
        right = {i for i, q in questions.items() if read_answer(said.get(i, ""), q["choices"])["answer"] == answers[i]}
        low, high = wilson_ci(len(right), len(questions))
        out[path.stem] = {"right": len(right), "of": len(questions), "answered": len(said), "ci95": [round(low, 4), round(high, 4)],
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                          "by_track": {"T%d" % t: sum(questions[i]["nivel"] == t for i in right) for t in TRACKS}}
    return out


def check(folder):
    """Everything a third party can verify once the key is public."""
    said = json.loads((folder / "commitment.json").read_text(encoding="utf-8"))
    exam, key = ((folder / f).read_text(encoding="utf-8") for f in ("questions.jsonl", "key.json"))
    k = json.loads(key)
    if commitment_for(sha_text(exam), sha_text(key), said["n"], "round-" + folder.name) != said["commitment"]:
        raise SystemExit("the questions or the key are not the committed ones")
    if build(int(k["seed"]), folder.name, k["lang"])[:2] != (exam, key):
        raise SystemExit("the seed does not produce these questions. Was the generator changed? Use commit %s" % said["code"])
    return score(folder, k["answers"])


def close_round(folder, master):
    lang = json.loads((folder / "commitment.json").read_text(encoding="utf-8"))["lang"]
    if (folder / "key.json").exists():
        raise SystemExit("round %s is already closed" % folder.name)
    save(folder / "key.json", first_valid(master, folder.name, lang)[1])
    try:
        results = check(folder)
    except SystemExit:
        (folder / "key.json").unlink()  # never publish a key that does not match
        raise
    save(folder / "results.json", json.dumps(results, indent=1) + "\n")
    return results


def table(root):
    out = ["# Rotating private rounds", "", "Each round has 400 new questions (Tracks 1 to 4). The key is published only when the round closes. Check one with",
           "`python scripts/leaderboard_rounds.py verify ROUND`. Chance is 25%.", "",
           "| Round | Model | Score | 95% interval | T1 | T2 | T3 | T4 |", "|---|---|---:|---|---:|---:|---:|---:|"]
    for folder in sorted((p for p in root.iterdir() if p.is_dir()), reverse=True):
        path = folder / "results.json"
        results = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        for name, r in sorted(results.items(), key=lambda x: -x[1]["right"]):
            out.append("| %s | %s | %.1f%% | %.1f to %.1f | %s |" % (folder.name, name, 100 * r["right"] / r["of"], *(100 * v for v in r["ci95"]),
                                                                     " | ".join(str(v) for v in r["by_track"].values())))
        if not results:
            out.append("| %s | %s | | | | | | |" % (folder.name, "no submissions" if path.exists() else "open"))
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("open", "close", "verify"))
    ap.add_argument("round")
    ap.add_argument("--lang", choices=("es", "en"), default="en")
    ap.add_argument("--root", type=Path, default=ROUNDS)
    a = ap.parse_args()
    if not re.fullmatch(r"\d{4}-\d{2}", a.round):
        raise SystemExit("the name of a round is YYYY-MM")
    folder = a.root / a.round
    if a.action == "open":
        print("open", a.round, "commitment", open_round(folder, master_key(), a.lang))
    elif a.action == "close":
        print(json.dumps(close_round(folder, master_key()), indent=1))
    else:
        if check(folder) != json.loads((folder / "results.json").read_text(encoding="utf-8")):
            raise SystemExit("the published results do not match the submissions")
        print("round", a.round, "verified")
    if a.action != "verify":
        save(a.root / "README.md", table(a.root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
