"""Verify and optionally apply an external NEXUS-CausalBench v2 submission.

A submission directory contains:
  submission.json  -- metadata (schema_version, model, provider, traces_file, ...)
  traces.jsonl     -- output of `benchmark/run_evals.py` for the 500 public dev items

The verifier never trusts claimed scores: it checks every trace's SHA-256 chain,
recomputes correctness from the public dev answers, recomputes all metrics and
only then (with --apply) updates benchmark/leaderboard.json + LEADERBOARD_V2.md.

Scope: automated verification covers the **public dev set only** (500 items with
answers): v3 (default, section `v3`), v2.2 (section `v2_2`), superseded v2.1
(section `v2_1`), or frozen v2.0 legacy (section `v2`; `--all` auto-selects from
each submission's declared benchmark). Answer-masked copies are the same questions (NOT held-out),
and private-seed/Live Seed exams require the organizer; neither is accepted as a
PR submission. This limit is enforced and reported in the output.

Usage:
  python scripts/verify_leaderboard_submission.py --submission-dir leaderboard/submissions/x
  python scripts/verify_leaderboard_submission.py --all --apply --update-curve
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH_DIR = ROOT / "benchmark"
sys.path.insert(0, str(BENCH_DIR))
import run_evals  # noqa: E402


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(s: str) -> str:
    return hashlib.sha256((s or "").encode("utf-8")).hexdigest()


def fail(msg: str):
    raise ValueError(msg)


def verify_submission(sub_dir: Path, bench_path: Path, expected_sha: str | None = None,
                      section: str | None = None) -> dict:
    sub_dir = Path(sub_dir)
    section = section or run_evals.leaderboard_section_for_bench(bench_path)
    meta_path = sub_dir / "submission.json"
    if not meta_path.exists():
        fail("missing submission.json")
    if sub_dir.stat().st_size and any(p.is_symlink() for p in sub_dir.rglob("*")):
        fail("symlinks are not allowed in submissions")
    sub = json.loads(meta_path.read_text(encoding="utf-8"))
    if not isinstance(sub, dict):
        fail("submission.json must be an object")
    if int(sub.get("schema_version", 0)) != 1:
        fail("schema_version must be 1")
    model = str(sub.get("model") or "").strip()
    provider = str(sub.get("provider") or "").strip()
    if not model or len(model) > 120 or not re.match(r"^[A-Za-z0-9_.:/@ +()\-]+$", model):
        fail("invalid model")
    if not provider or len(provider) > 60 or not re.match(r"^[A-Za-z0-9_.\-]+$", provider):
        fail("invalid provider")
    bench_name = str(sub.get("benchmark") or "")
    if bench_name != bench_path.name:
        fail("benchmark must be '%s' (public dev set); answer-masked/private-seed submissions are organizer-run only" % bench_path.name)
    bench_text = bench_path.read_text(encoding="utf-8")
    bench_sha = sha256_text(bench_text)
    if expected_sha and str(sub.get("bench_sha256") or "") != expected_sha:
        fail("bench_sha256 does not match leaderboard.json %s.bench_sha256" % section)
    if str(sub.get("bench_sha256") or "") not in (bench_sha, ""):
        fail("submission bench_sha256 mismatch (expected %s)" % bench_sha[:16])
    if not sub.get("bench_sha256"):
        fail("submission must declare bench_sha256")
    traces_name = str(sub.get("traces_file") or "traces.jsonl")
    if Path(traces_name).name != traces_name or traces_name in ("", ".", ".."):
        fail("traces_file must be a plain file name inside the submission directory")
    traces_path = sub_dir / traces_name
    if not traces_path.exists():
        fail("missing traces file: %s" % traces_name)
    if traces_path.stat().st_size > 50 * 1024 * 1024:
        fail("traces file too large (>50MB)")
    rows = [json.loads(l) for l in bench_text.splitlines() if l.strip()]
    if len(rows) != 500:
        fail("benchmark must contain 500 items")
    by_id = {r["id"]: r for r in rows}
    traces = [json.loads(l) for l in traces_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if len(traces) != 500:
        fail("expected exactly 500 traces, got %d" % len(traces))
    seen = set()
    verified = []
    mismatches = []
    for i, t in enumerate(traces):
        if not isinstance(t, dict):
            fail("trace %d is not an object" % i)
        tid = t.get("id")
        if tid not in by_id:
            fail("unknown trace id: %r" % (tid,))
        if tid in seen:
            fail("duplicate trace id: %s" % tid)
        seen.add(tid)
        r = by_id[tid]
        for k in ("trace_sha256", "response_sha256", "prompt_sha256"):
            if not isinstance(t.get(k), str) or len(t[k]) != 64:
                fail("trace %s missing valid %s" % (tid, k))
        body = {k: v for k, v in t.items() if k != "trace_sha256"}
        if sha256_text(canon(body)) != t["trace_sha256"]:
            fail("trace_sha256 mismatch for %s" % tid)
        if sha256_text(str(t.get("raw_response") or "")) != t["response_sha256"]:
            fail("response_sha256 mismatch for %s" % tid)
        if sha256_text(str(r.get("prompt") or "")) != t["prompt_sha256"]:
            fail("prompt_sha256 mismatch for %s" % tid)
        if t.get("item_sha256") != r.get("item_sha256"):
            fail("item_sha256 mismatch for %s" % tid)
        if t.get("provider") != provider or t.get("model") != model:
            fail("trace provider/model mismatch for %s" % tid)
        if int(t.get("nivel", 0)) != int(r.get("nivel", 0)):
            fail("level mismatch for %s" % tid)
        if bool(t.get("is_canary")) != bool(r.get("is_canary")):
            fail("canary flag mismatch for %s" % tid)
        if t.get("answer") != r.get("answer"):
            fail("answer mismatch for %s" % tid)
        got = t.get("got")
        correct = bool(got is not None and got == r.get("answer"))
        if bool(t.get("correct")) != correct:
            fail("correct field mismatch for %s (got=%r expected=%r)" % (tid, got, r.get("answer")))
        if got is not None and got not in (r.get("choices") or []):
            fail("got is not one of the item choices for %s" % tid)
        # `got` is written by the submitter: it must follow from the raw response.
        raw = run_evals.ModelText.of(t.get("raw_response"), t.get("finish_reason"))
        parsed_ex = run_evals.read_answer(raw, r.get("choices") or [])
        parsed = parsed_ex["answer"]
        if parsed != got:
            fail("got does not follow from raw_response for %s (got=%r parsed=%r)" % (tid, got, parsed))
        tt = dict(t)
        tt["correct"] = correct
        # Statuses and probe metrics reach the leaderboard: recompute them too.
        tt["answer_status"] = "truncated" if t.get("answer_status") == "truncated" and got is None else parsed_ex["status"]
        tt.update(run_evals.item_cause(r))
        if int(r.get("nivel", 0)) == 5:
            try:
                run_evals.replay_probes(r, t)
            except ValueError as exc:
                fail("probes of %s cannot be reproduced: %s" % (tid, exc))
        verified.append(tt)
    if seen != set(by_id):
        fail("traces do not cover all 500 benchmark ids")
    summary = run_evals.summarize(verified)
    claims = sub.get("claimed") or {}
    if claims:
        if "raw_score" in claims and abs(float(claims["raw_score"]) - float(summary["score_bruto"])) > 1e-4:
            fail("claimed raw_score %.4f != recomputed %.4f" % (float(claims["raw_score"]), summary["score_bruto"]))
        if "canary_accuracy" in claims and abs(float(claims["canary_accuracy"]) - float(summary["canary_accuracy"])) > 1e-4:
            fail("claimed canary_accuracy %.4f != recomputed %.4f" % (float(claims["canary_accuracy"]), summary["canary_accuracy"]))
    trace_root = sha256_text("".join(sorted(t["trace_sha256"] for t in verified)))
    return {"submission": sub, "provider": provider, "model": model, "summary": summary,
            "rows": rows, "traces": verified, "bench_sha256": bench_sha, "section": section,
            "traces_sha256_root": trace_root, "traces_file": str(traces_path)}


def apply_verified(res: dict, lb_path: Path, md_path: Path, bench_path: Path, update_curve: bool = False,
                   curve_outputs: dict | None = None, section: str | None = None) -> dict:
    section = section or res.get("section") or run_evals.leaderboard_section_for_bench(bench_path)
    entry = run_evals.update_leaderboard(res["summary"], res["provider"], res["model"], res["rows"], res["traces"],
                                         lb_path=lb_path, md_path=md_path, bench_path=bench_path, section=section)
    out = {"entry": entry, "applied_to": str(lb_path), "section": section}
    if update_curve:
        try:
            import canary_curve
            co = curve_outputs or {}
            canary_curve.write_outputs(lb_path=lb_path, md_path=md_path,
                                       json_out=Path(co.get("json_out") or (BENCH_DIR / "canary_curve.json")),
                                       md_out=Path(co.get("md_out") or (BENCH_DIR / "CANARY_CURVE.md")),
                                       svg_out=Path(co.get("svg_out") or (ROOT / "docs" / "assets" / "canary_curve.svg")),
                                       section=section)
            out["canary_curve"] = True
        except Exception as e:  # pragma: no cover - curve is optional helper
            out["canary_curve_error"] = str(e)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--submission-dir", default="")
    ap.add_argument("--all", action="store_true", help="verify every leaderboard/submissions/*/submission.json")
    ap.add_argument("--submissions-root", default=str(ROOT / "leaderboard" / "submissions"))
    ap.add_argument("--bench", default="",
                    help="public dev benchmark file (single submission default: corrected v2.1; "
                         "--all without --bench auto-selects the declared v2.0/v2.1 file)")
    ap.add_argument("--section", default="", help="leaderboard.json section (auto from bench name: v2_1 or v2)")
    ap.add_argument("--leaderboard", default=str(BENCH_DIR / "leaderboard.json"))
    ap.add_argument("--md", default="", help="Markdown out (auto: LEADERBOARD_V2_1.md or LEADERBOARD_V2.md)")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--update-curve", action="store_true")
    ap.add_argument("--curve-json", default=str(BENCH_DIR / "canary_curve.json"))
    ap.add_argument("--curve-md", default=str(BENCH_DIR / "CANARY_CURVE.md"))
    ap.add_argument("--curve-svg", default=str(ROOT / "docs" / "assets" / "canary_curve.svg"))
    a = ap.parse_args()
    lb_path = Path(a.leaderboard)
    allowed_benches = {p.name: p for p in (
        BENCH_DIR / "causal_bench_v2_500.jsonl", BENCH_DIR / "causal_bench_v2_1_500.jsonl",
        BENCH_DIR / "causal_bench_v2_2_500.jsonl", BENCH_DIR / "causal_bench_v3_500.jsonl",
        BENCH_DIR / "causal_bench_v3_1_500.jsonl", BENCH_DIR / "causal_bench_v3_1_en_500.jsonl") if p.exists()}

    def expected_sha_for(section: str):
        if not lb_path.exists():
            return None
        try:
            return (json.loads(lb_path.read_text(encoding="utf-8")).get(section) or {}).get("bench_sha256")
        except Exception:
            return None

    dirs = []
    if a.all:
        root = Path(a.submissions_root)
        dirs = sorted({p.parent for p in root.glob("*/submission.json")})
        dirs += sorted({p.parent for p in root.glob("*/*/submission.json")})
        # Support one level of topic grouping: submissions/<topic>/<slug>/submission.json
        dirs += sorted({p.parent for p in root.glob("*/*/*/submission.json")})
        dirs = sorted(set(dirs))
    elif a.submission_dir:
        dirs = [Path(a.submission_dir)]
    if not dirs:
        print("LEADERBOARD VERIFY: no submissions found")
        return 0
    failed = 0
    for d in dirs:
        try:
            if a.all and not a.bench:
                meta = json.loads((d / "submission.json").read_text(encoding="utf-8"))
                declared = str(meta.get("benchmark") or "")
                if declared not in allowed_benches:
                    fail("unknown benchmark %r (allowed: %s)" % (declared, ", ".join(sorted(allowed_benches))))
                bench_path = allowed_benches[declared]
            else:
                bench_path = Path(a.bench) if a.bench else run_evals.BENCH_V31
            section = a.section or run_evals.leaderboard_section_for_bench(bench_path)
            md_path = Path(a.md) if a.md else run_evals.default_md_for_section(section)
            expected_sha = expected_sha_for(section)
            res = verify_submission(d, bench_path, expected_sha, section=section)
        except Exception as e:
            failed += 1
            print("SUBMISSION INVALID", d, "->", e)
            continue
        summary = res["summary"]
        line = {"dir": str(d), "provider": res["provider"], "model": res["model"],
                "raw_score": summary["score_bruto"], "canary_accuracy": summary["canary_accuracy"],
                "ambiguous_responses": summary.get("ambiguous_responses", 0),
                "ambiguous_rate": summary.get("ambiguous_rate", 0.0),
                "canary_n": summary["canary"]["n"], "traces_sha256_root": res["traces_sha256_root"],
                "section": section, "bench_scope": "public_dev_only", "n": 500}
        if a.apply:
            line["apply"] = apply_verified(res, lb_path, md_path, bench_path, update_curve=a.update_curve,
                                           curve_outputs={"json_out": a.curve_json, "md_out": a.curve_md,
                                                          "svg_out": a.curve_svg}, section=section)
        print("SUBMISSION VERIFIED", json.dumps(line, ensure_ascii=False))
    if failed:
        print("LEADERBOARD VERIFY: FAIL (%d invalid)" % failed)
        return 1
    print("LEADERBOARD VERIFY: PASS (%d submission(s))" % len(dirs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
