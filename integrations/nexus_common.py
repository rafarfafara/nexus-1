"""What the three integrations share: the public items and the scorer of the repository."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))
import i18n_v31, nexus_v3  # noqa: E401, E402, F401 - run_evals imports them later, when a framework may have reset sys.path
from run_evals import evaluate_interactive, read_answer  # noqa: E402

FILES = {"es": ROOT / "benchmark" / "causal_bench_v3_1_500.jsonl", "en": ROOT / "benchmark" / "causal_bench_v3_1_en_500.jsonl"}


def items(lang="en", tracks=(1, 2, 3, 4, 5)):
    with open(FILES[lang], encoding="utf-8") as f:
        return [r for r in map(json.loads, f) if r["nivel"] in tracks]


def is_right(text, choices, answer, truncated=False):
    return read_answer(text, list(choices), truncated)["answer"] == answer


__all__ = ["FILES", "evaluate_interactive", "is_right", "items"]
