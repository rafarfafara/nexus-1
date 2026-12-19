"""Command line interface for the nexus-causal package.

Subcommands:
  selftest              validate bundled worlds solver + benchmark v2 data + engine smoke
  demo                  run the v3 Generalization Challenge demo table
  worlds                emit generated exact SCM items as JSON
  bench-info            print bundled benchmark metadata / hashes
  make                  5-line engine demo (NEXUS-0 deterministic engine)

All commands are offline; no API keys or network calls are used.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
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


def bench_info() -> dict:
    dev = _data("causal_bench_v2_500.jsonl")
    blind = _data("causal_bench_v2_500_blind.jsonl")
    rows = [json.loads(l) for l in dev.read_text(encoding="utf-8").splitlines() if l.strip()]
    brows = [json.loads(l) for l in blind.read_text(encoding="utf-8").splitlines() if l.strip()]
    by_level = {}
    for lvl in range(1, 6):
        rs = [r for r in rows if int(r.get("nivel", 0)) == lvl]
        by_level[str(lvl)] = {"n": len(rs), "canaries": sum(1 for r in rs if r.get("is_canary"))}
    return {
        "benchmark": "NEXUS-CausalBench v2",
        "dev_items": len(rows), "blind_items": len(brows),
        "canaries": sum(1 for r in rows if r.get("is_canary")),
        "levels": by_level,
        "dev_sha256": hashlib.sha256(dev.read_text(encoding="utf-8").encode("utf-8")).hexdigest(),
        "blind_sha256": hashlib.sha256(blind.read_text(encoding="utf-8").encode("utf-8")).hexdigest(),
        "note": ("Public dev file includes answers; blind file withholds answers and is for "
                 "held-out runs with the private key / Live Seed. The 75 canaries are an "
                 "integrity check, not a capability correction."),
    }


def cmd_selftest(args) -> int:
    from . import worlds as cw
    cw._selftest()
    info = bench_info()
    assert info["dev_items"] == 500 and info["blind_items"] == 500 and info["canaries"] == 75
    assert info["dev_sha256"].startswith("b4c805b8ae9099b7"), info["dev_sha256"]
    assert all(info["levels"][str(i)]["n"] == 100 and info["levels"][str(i)]["canaries"] == 15 for i in range(1, 6))
    # Engine smoke: 3 ticks, deterministic seed.
    from . import make
    env = make("selftest", seed=999)
    obs0 = env.reset()
    obs1, events, dag = env.step()
    assert obs1["year"] == obs0["year"] + env.cfg.year_step
    assert isinstance(events, list) and isinstance(dag, list)
    print("NEXUS-CAUSAL SELFTEST: PASS", json.dumps({
        "version": __import__("nexus_causal").__version__, "dev_items": info["dev_items"],
        "blind_items": info["blind_items"], "canaries": info["canaries"],
        "dev_sha256": info["dev_sha256"][:16], "engine_year_step": env.cfg.year_step}))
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
