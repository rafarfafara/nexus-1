"""Update the two public Hugging Face datasets with what changed in this repository.

  nexus-causal-traces-50k   only the card (the 50,000 rows are not touched)
  nexus-causal-bench-v2     v3.1 files, card, spec and leaderboard

Without --upload it only compares local and remote files. Uploading needs a write token
in HF_TOKEN and `pip install huggingface_hub`. Files that did not change are skipped, and
each dataset gets one commit, which Hugging Face can revert.

Usage:
  python scripts/upload_hf_updates.py
  HF_TOKEN=... python scripts/upload_hf_updates.py --upload
"""
from __future__ import annotations

import argparse
import os
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
OWNER = "rafaaaa121212"
V31 = ["causal_bench_v3_1%s_500%s.jsonl" % (lang, masked) for lang in ("", "_en") for masked in ("", "_answer_masked")]
PLAN = {
    "nexus-causal-traces-50k": (
        {"README.md": ROOT / "release" / "training" / "CAUSAL_50K_HF_CARD.md"},
        "Document known problems found in the traces"),
    "nexus-causal-bench-v2": (
        {"README.md": B / "HF_DATASET_CARD.md", "NEXUS_V3.md": B / "NEXUS_V3.md",
         "leaderboard.json": B / "leaderboard.json", **{n: B / n for n in V31}},
        "Add NEXUS-CausalBench v3.1 (Spanish and English), default benchmark"),
}


def remote_bytes(repo: str, name: str):
    url = "https://huggingface.co/datasets/%s/%s/resolve/main/%s" % (OWNER, repo, name)
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upload", action="store_true", help="publish; needs HF_TOKEN with write access")
    a = ap.parse_args()
    token = os.environ.get("HF_TOKEN", "")
    if a.upload and not token:
        print("[hf] BLOCKED: HF_TOKEN is not set. Nothing uploaded.")
        return 2
    for repo, (files, message) in PLAN.items():
        changed = []
        for name, path in files.items():
            old = remote_bytes(repo, name)
            state = "new" if old is None else ("same" if old == path.read_bytes() else "changed")
            print("[hf] %-26s %-46s %s" % (repo, name, state))
            if state != "same":
                changed.append((name, path))
        if not (a.upload and changed):
            continue
        from huggingface_hub import CommitOperationAdd, HfApi
        info = HfApi(token=token).create_commit(
            "%s/%s" % (OWNER, repo), repo_type="dataset", commit_message=message,
            operations=[CommitOperationAdd(name, str(path)) for name, path in changed])
        print("[hf] uploaded:", info.commit_url)
    if not a.upload:
        print("[hf] comparison only: nothing uploaded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
