"""Check the written reasoning of a model against the exact world, not only its final letter.

It needs no judge model. In every step-by-step answer it looks for statements that can be verified:

  Track 1  the capture probability that the text gives for each factor when it is set to 1
  Track 2, 3  every arrow it quotes, and which of the true backdoor paths it names
  Track 4  the strategy it attributes to the observer

A right answer is `supported` if the statements that its track needs are present and true:
the four probabilities, every backdoor path and no false arrow, or the right strategy. The parser reads
plain text and can miss an unusual wording, so `supported` is a lower limit.

  python benchmark/audit_reasoning.py [--json benchmark/reasoning_report.json]
  python benchmark/audit_reasoning.py --show gemma-3-4b 3 5      print 5 judged answers of Track 3
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

BENCH = Path(__file__).resolve().parent
REPORT = BENCH / "reasoning_report.json"
TRACES = BENCH / "traces" / "local_v3_1"
STRATEGIES = {"evitar": "avoid", "atraer": "attract", "analizar": "analyze", "oportunismo": "opportunism"}
RIGHT, LEFT = r"(?:->|-->|→|⟶|\\(?:right|long|to)[a-z]*)", r"(?:<-|<--|←|⟵|\\left[a-z]*)"


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def arrows_quoted(text, nodes):
    """[(from, to)] for every arrow between two nodes, and the chains of nodes they form."""
    text = re.sub(r"[`*$_{}()]|\\text", "", text)
    name = "(?:%s)" % "|".join(sorted(map(re.escape, nodes), key=len, reverse=True))
    out, chains = [], []
    for m in re.finditer(r"(?<![A-Za-z0-9])%s(?:\s*(?:%s|%s)\s*%s(?![A-Za-z0-9]))+" % (name, RIGHT, LEFT, name), text):
        parts = re.split(r"\s*(%s|%s)\s*" % (RIGHT, LEFT), m.group())
        chain = parts[::2]
        for a, sign, b in zip(chain, parts[1::2], chain[1:]):
            out.append((a, b) if re.fullmatch(RIGHT, sign) else (b, a))
        chains.append(tuple(chain))
    return out, chains


def backdoor_paths(edges):
    """Every simple path from X to Y whose first arrow points to X, as a tuple of nodes."""
    near = {}
    for a, b in edges:
        near.setdefault(a, set()).add(b)
        near.setdefault(b, set()).add(a)
    found, stack = [], [("X", p) for p in (a for a, b in edges if b == "X")]
    while stack:
        path = stack.pop()
        if path[-1] == "Y":
            found.append(path)
            continue
        stack += [path + (v,) for v in near[path[-1]] if v not in path]
    return found


DOUBT = re.compile(r"\?|\bno\b|\bnot\b|n't\b|\bnone\b|\bwait\b|\bif\b|\bonly\b|\binstead\b|\bactually\b|❌|✗", re.I)


def judge_graph(text, gt):
    dag = gt.get("full_dag") or gt
    edges = {tuple(e) for e in dag["edges"]}
    _, chains = arrows_quoted(text, dag["nodes"])
    # An arrow counts as stated only in a line without questions or negations. "X -> Y" may just name the effect.
    quoted = {e for line in text.split("\n") if not DOUBT.search(line) for e in arrows_quoted(line, dag["nodes"])[0]} - {("X", "Y")}
    false = sorted(e for e in quoted if e not in edges)
    said = set(chains) | {c[::-1] for c in chains}
    paths = backdoor_paths(edges)
    named = [p for p in paths if any(p == c[i:i + len(p)] for c in said for i in range(len(c)))]
    return {"false_statements": ["%s -> %s" % e for e in false], "statements": len(quoted), "paths": len(paths), "paths_named": len(named),
            "supported": not false and len(named) == len(paths)}


def judge_capture(text, gt):
    text = text.replace("*", " ").replace("\\", "")
    truth = {gt["canary_alias"][f]: p for f, p in gt["candidate_p_canonical"].items()}
    marks = sorted((m.start(), f) for f in truth for m in re.finditer(r"\b%s\b" % re.escape(f), text, re.I))
    given = {}
    for i, (at, f) in enumerate(marks):
        end = next((b for b, g in marks[i + 1:] if g != f), len(text))
        numbers = re.findall(r"(?:=|≈|~|\bis\b|:)\s*(\d?\.\d{2,})\b(?!\s*[x×*·])", text[at:end])
        if numbers:
            given.setdefault(f, []).extend(float(x) for x in numbers)
    right = {f: any(abs(x - truth[f]) <= 0.006 for x in given.get(f, [])) for f in truth}
    return {"statements": len(given), "right_statements": sum(right.values()),
            "false_statements": ["%s: %s, not %.3f" % (f, given[f][-1], truth[f]) for f in given if not right[f]], "supported": all(right.values())}


def judge_observer(text, gt):
    found = re.findall(r"\b(%s)\b" % "|".join(STRATEGIES.values()), text, re.I)
    last, truth = found[-1].lower() if found else None, STRATEGIES[gt["strategy"]]
    return {"statements": int(bool(found)), "false_statements": [] if last in (None, truth) else ["strategy: %s, not %s" % (last, truth)],
            "supported": last == truth}


JUDGES = {1: judge_capture, 2: judge_graph, 3: judge_graph, 4: judge_observer}


def judged(path, bench):
    for r in load(path):
        yield r, JUDGES[r["nivel"]](r["raw_response"] or "", bench[r["id"]]["ground_truth"])


def summary(rows):
    right = [j for r, j in rows if r["correct"]]
    out = {"n": len(rows), "right": len(right), "right and supported": sum(j["supported"] for j in right),
           "right with a false statement": sum(bool(j["false_statements"]) for j in right),
           "wrong with a false statement": sum(bool(j["false_statements"]) for r, j in rows if not r["correct"])}
    if "paths" in rows[0][1]:
        out["backdoor paths named, %"] = round(100 * sum(j["paths_named"] for _, j in rows) / sum(j["paths"] for _, j in rows), 1)
        out["arrows quoted that do not exist, %"] = round(100 * sum(len(j["false_statements"]) for _, j in rows) / max(1, sum(j["statements"] for _, j in rows)), 1)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--show", nargs=3, metavar=("MODEL", "TRACK", "N"))
    a = ap.parse_args()
    bench = {r["id"]: r for r in load(BENCH / "causal_bench_v3_1_en_500.jsonl")}
    res = {}
    for path in sorted(TRACES.glob("*_en_steps.jsonl")):
        model, rows = path.name.split("_")[0], list(judged(path, bench))
        for track in sorted({r["nivel"] for r, _ in rows}):
            part = [(r, j) for r, j in rows if r["nivel"] == track]
            res.setdefault(model, {})["T%d" % track] = summary(part)
            if a.show and a.show[:2] == [model, str(track)]:
                for r, j in part[:int(a.show[2])]:
                    print("#" * 20, r["id"], "RIGHT" if r["correct"] else "WRONG", j, "\n" + r["raw_response"])
    if not a.show:
        print(json.dumps(res, indent=1))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
