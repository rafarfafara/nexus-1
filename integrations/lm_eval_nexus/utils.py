"""Data and scoring for the lm-evaluation-harness task."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import nexus_common as nc  # noqa: E402


def load(**_):
    import datasets
    rows = [{k: r[k] for k in ("id", "nivel", "prompt", "choices", "answer")} for r in nc.items("en", (1, 2, 3, 4))]
    return {"test": datasets.Dataset.from_list(rows)}


def process_results(doc, results):
    right = float(nc.is_right(results[0], doc["choices"], doc["answer"]))
    return {"acc": right, **{"track_%d" % t: right if doc["nivel"] == t else None for t in (1, 2, 3, 4)}}


def mean_of_track(values):
    kept = [v for v in values if v is not None]
    return sum(kept) / len(kept) if kept else float("nan")
