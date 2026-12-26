"""Command line: causal-audit test.jsonl [--train train.jsonl] [--group story]"""
import argparse
import csv
import json
import sys
from pathlib import Path

from .audit import audit, markdown


def load(path, a):
    path = Path(path)
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f)) if path.suffix == ".csv" else [json.loads(x) for x in f if x.strip()]
    if not rows:
        raise SystemExit("ERROR: %s has no rows" % path)
    missing = [c for c in (a.question, a.answer) if c not in rows[0]]
    if missing:
        raise SystemExit("ERROR: %s has no column %s. Columns: %s" % (path.name, missing, sorted(rows[0])))
    labels = sorted({str(r[a.answer]) for r in rows})
    items = []
    for i, r in enumerate(rows):
        choices = r.get(a.choices) or labels
        choices = [str(c) for c in (json.loads(choices) if isinstance(choices, str) else choices)]
        answer = r[a.answer]
        if str(answer) in choices:
            index = choices.index(str(answer))
        elif str(answer) in list("ABCDEFGHIJ")[:len(choices)]:
            index = "ABCDEFGHIJ".index(str(answer))
        else:
            raise SystemExit("ERROR: row %d: the answer %r is not one of the options" % (i + 1, answer))
        items.append({"question": str(r[a.question]), "choices": choices, "answer": index,
                      "group": str(r[a.group]) if a.group else str(i)})
    return items


def main(argv=None):
    p = argparse.ArgumentParser(prog="causal-audit", description="Solvers that see only part of each question.")
    p.add_argument("data", help="JSONL or CSV with one question per row")
    p.add_argument("--train", help="training split; without it, cross-validation")
    p.add_argument("--question", default="question", help="column with the text")
    p.add_argument("--choices", default="choices", help="column with the options; if absent, the set of answers")
    p.add_argument("--answer", default="answer", help="column with the right option (text or letter)")
    p.add_argument("--group", help="column that ties related questions (story, graph): held out together")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--json", type=Path, help="write the full report here")
    p.add_argument("--fail-above", type=float, help="exit code 1 if a solver passes this accuracy (0 to 1)")
    a = p.parse_args(argv)
    report = audit(load(a.data, a), load(a.train, a) if a.train else None, seed=a.seed)
    print(markdown(report, Path(a.data).name))
    if a.json:
        a.json.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    scores = [r["accuracy"] for r in [*report["solvers"].values(), *report.get("leaks", {}).values()] if isinstance(r, dict)]
    return int(a.fail_above is not None and max(scores) > a.fail_above)


if __name__ == "__main__":
    sys.exit(main())
