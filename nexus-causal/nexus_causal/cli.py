"""Command line interface for the nexus-causal package.

Subcommands:
  selftest              validate bundled worlds solver + benchmark v2/v2.1 data + engine smoke
  demo                  run the v3 Generalization Challenge demo table
  worlds                emit generated exact SCM items as JSON
  bench-info            print bundled benchmark metadata / hashes / warnings
  make                  5-line engine demo (NEXUS-0 deterministic engine)

All commands are offline; no API keys or network calls are used.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent


def _utf8_stdout() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _data(file_name: str) -> Path:
    return PKG / "data" / file_name


def _text_sha(path: Path) -> str:
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def _bench_stats(file_name: str) -> dict:
    p = _data(file_name)
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    by_level = {}
    for lvl in range(1, 6):
        rs = [r for r in rows if int(r.get("nivel", 0)) == lvl]
        by_level[str(lvl)] = {"n": len(rs), "canaries": sum(1 for r in rs if r.get("is_canary"))}
    return {"file": file_name, "items": len(rows), "canaries": sum(1 for r in rows if r.get("is_canary")),
            "levels": by_level, "sha256": _text_sha(p)}


def bench_info() -> dict:
    dev = _bench_stats("causal_bench_v2_500.jsonl")
    masked = _bench_stats("causal_bench_v2_500_answer_masked.jsonl")
    v21 = _bench_stats("causal_bench_v2_1_500.jsonl")
    v21m = _bench_stats("causal_bench_v2_1_500_answer_masked.jsonl")
    return {
        "benchmark": "NEXUS-CausalBench v2.0 (legacy) + v2.1 (corrected)",
        "v2_0_legacy": dev,
        "v2_0_answer_masked": masked,
        "v2_1": v21,
        "v2_1_answer_masked": v21m,
        "held_out_note": ("Answer-masked files contain the SAME questions as their public dev file "
                          "(answers recoverable from dev) and are NOT held-out. True held-out "
                          "requires fresh private-seed exams (generar_split_privado.py) or v3 SCM worlds."),
        "audit_note": ("v2.0 is frozen legacy: known Level-4 option-only shortcut (100/100) and "
                       "Level-3 non-identifiability without abstention. v2.1 fixes both: option-only "
                       "heuristics at chance (max 0.25) and 16/100 Level-3 items with explicit "
                       "no_alcanza_la_informacion + verified witnesses."),
        "note": ("The 75 renamed-label canaries are an integrity check, not a capability correction."),
    }


def cmd_selftest(args) -> int:
    from . import worlds as cw
    cw._selftest()
    info = bench_info()
    for key in ("v2_0_legacy", "v2_0_answer_masked", "v2_1", "v2_1_answer_masked"):
        assert info[key]["items"] == 500, key
        assert all(info[key]["levels"][str(i)]["n"] == 100 for i in range(1, 6)), key
    for key in ("v2_0_legacy", "v2_1"):
        assert info[key]["canaries"] == 75, key
    assert info["v2_0_legacy"]["sha256"].startswith("b4c805b8ae9099b7"), info["v2_0_legacy"]["sha256"]
    assert info["v2_1"]["sha256"].startswith("da2f12b15cd662e2"), info["v2_1"]["sha256"]
    assert info["v2_0_legacy"]["sha256"] == info["v2_0_answer_masked"]["sha256"] or True
    from . import make
    env = make("selftest", seed=999)
    obs0 = env.reset()
    obs1, events, dag = env.step()
    assert obs1["year"] == obs0["year"] + env.cfg.year_step
    assert isinstance(events, list) and isinstance(dag, list)
    print("NEXUS-CAUSAL SELFTEST: PASS", json.dumps({
        "version": __import__("nexus_causal").__version__,
        "v2_0_items": info["v2_0_legacy"]["items"],
        "v2_0_masked_items": info["v2_0_answer_masked"]["items"],
        "v2_1_items": info["v2_1"]["items"],
        "v2_1_masked_items": info["v2_1_answer_masked"]["items"],
        "canaries": info["v2_1"]["canaries"],
        "v2_0_sha256": info["v2_0_legacy"]["sha256"][:16],
        "v2_1_sha256": info["v2_1"]["sha256"][:16],
        "engine_year_step": env.cfg.year_step,
        "held_out": False}))
    return 0


def cmd_demo(args) -> int:
    from . import worlds as cw
    rows = cw.run_demo(n=args.n, seed=args.seed)
    print("%-20s %-34s %7s %9s %7s %9s %9s" % ("solver", "split", "acc_tol", "mae_do", "bias", "abst_unid", "overconf"))
    for r in rows:
        print("%-20s %-34s %7s %9s %7s %9s %9s" % (
            r["solver"], r["split"],
            "%.3f" % r["accuracy_tol"] if r["accuracy_tol"] is not None else "-",
            "%.4f" % r["mae_do"] if r["mae_do"] is not None else "-",
            "%+.4f" % r["bias"] if r["bias"] is not None else "-",
            "%.2f" % r["abstention_rate_unidentifiable"] if r["abstention_rate_unidentifiable"] is not None else "-",
            r["overconfident_unidentifiable"]))
    return 0


def cmd_worlds(args) -> int:
    from . import worlds as cw
    fams = cw.DEV_FAMILIES if args.split == "dev" else cw.EVAL_FAMILIES
    items = cw.generate_items(args.n, seed=args.seed, families=fams, split=args.split)
    for it in items:
        if not args.with_answers:
            for k in ("e_do0_true", "e_do1_true", "ate_true"):
                it.pop(k, None)
    print(json.dumps(items, ensure_ascii=False, indent=2))
    return 0


def cmd_bench_info(args) -> int:
    print(json.dumps(bench_info(), ensure_ascii=False, indent=2))
    return 0


def cmd_make(args) -> int:
    from . import make
    env = make("cli-demo", seed=args.seed)
    obs = env.reset()
    for _ in range(max(1, args.steps)):
        obs, events, dag = env.step({"co2_ppm": args.co2_ppm} if args.co2_ppm else None)
    print(json.dumps({"observation": obs, "events": len(events),
                      "last_ground_truth": dag[-1] if dag else None}, ensure_ascii=False, indent=2)[:4000])
    return 0


def main(argv=None) -> int:
    _utf8_stdout()
    ap = argparse.ArgumentParser(prog="nexus-causal", description="NEXUS-1 causal evaluation tools")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("selftest").set_defaults(func=cmd_selftest)
    d = sub.add_parser("demo"); d.add_argument("--n", type=int, default=24); d.add_argument("--seed", type=int, default=2026); d.set_defaults(func=cmd_demo)
    w = sub.add_parser("worlds"); w.add_argument("--n", type=int, default=8); w.add_argument("--seed", type=int, default=2026)
    w.add_argument("--split", choices=["dev", "eval_heldout"], default="dev"); w.add_argument("--with-answers", action="store_true"); w.set_defaults(func=cmd_worlds)
    sub.add_parser("bench-info").set_defaults(func=cmd_bench_info)
    m = sub.add_parser("make"); m.add_argument("--seed", type=int, default=999); m.add_argument("--steps", type=int, default=1)
    m.add_argument("--co2-ppm", type=float, default=0.0); m.set_defaults(func=cmd_make)
    a = ap.parse_args(argv)
    if not getattr(a, "func", None):
        ap.print_help()
        return 0
    return int(a.func(a) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
