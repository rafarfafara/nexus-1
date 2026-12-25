"""Tokens, cost and commands to evaluate models with high reasoning budgets. It makes no call and spends nothing.

  python scripts/frontier_plan.py --model openai/MODEL --price-in 2 --price-out 8 --reasoning-tokens 8000

Prices are in dollars per million tokens and are yours to look up: they change, so none is stored here.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark" / "causal_bench_v3_1_en_500.jsonl"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--price-in", type=float, required=True)
    ap.add_argument("--price-out", type=float, required=True)
    ap.add_argument("--reasoning-tokens", type=int, default=8000, help="mean output tokens per call, reasoning included")
    ap.add_argument("--epochs", type=int, default=1)
    a = ap.parse_args()
    rows = [json.loads(line) for line in BENCH.read_text(encoding="utf-8").splitlines()]
    total = 0.0
    print("%-8s %6s %12s %12s %9s" % ("track", "calls", "input", "output", "dollars"))
    for t in range(1, 6):
        prompts = [r["prompt"] for r in rows if r["nivel"] == t]
        calls = 4 if t == 5 else 1  # up to three probes and the answer, with the whole prompt again each time
        read = sum(len(p) for p in prompts) / 2.5 * calls * a.epochs  # digits and symbols: about 2.5 characters per token
        written = len(prompts) * calls * a.reasoning_tokens * a.epochs
        cost = (read * a.price_in + written * a.price_out) / 1e6
        total += cost
        print("%-8s %6d %12d %12d %9.2f" % ("T%d" % t, len(prompts) * calls * a.epochs, read, written, cost))
    print("total: about %.2f dollars. Start with --limit 20 to measure the real tokens before the full run.\n" % total)
    print("inspect eval integrations/inspect_nexus.py --model %s --reasoning-effort high --max-tokens %d --epochs %d" % (a.model, 4 * a.reasoning_tokens, a.epochs))
    print("Report: the date, the exact model name returned, the effort, the token limit, and how many answers were cut.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
