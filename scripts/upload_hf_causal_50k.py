"""Upload the 50,000-trace causal SFT/DPO dataset to Hugging Face.

Requires a Hugging Face write token (env HF_TOKEN or --token) and network access.
By default only runs a local verification and prints the plan (`--dry-run`).
This script never stores the token and never marks the dataset as uploaded on
failure.

Usage:
  python scripts/upload_hf_causal_50k.py --dry-run
  HF_TOKEN=... python scripts/upload_hf_causal_50k.py \
      --repo-id rafaaaa121212/nexus-causal-traces-50k
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "release" / "training" / "nexus_causal_50k"
MANIFEST = ROOT / "release" / "training" / "CAUSAL_50K_MANIFEST.json"
CARD = ROOT / "release" / "training" / "CAUSAL_50K_HF_CARD.md"
DEFAULT_REPO = "rafaaaa121212/nexus-causal-traces-50k"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_local() -> dict:
    if not MANIFEST.exists():
        raise SystemExit("missing manifest: %s" % MANIFEST)
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if m.get("total") != 50000:
        raise SystemExit("manifest total != 50000: %r" % m.get("total"))
    for key in ("sft", "dpo"):
        info = m["files"][key]
        p = SRC / info["file"]
        if not p.exists():
            raise SystemExit("missing dataset file: %s (run benchmark/build_causal_traces_50k.py)" % p)
        if p.stat().st_size != info["bytes"] or sha256_file(p) != info["sha256"]:
            raise SystemExit("hash/size mismatch for %s against manifest" % p)
        with open(p, encoding="utf-8") as fh:
            n = sum(1 for _ in fh)
        if n != 50000:
            raise SystemExit("%s has %d lines, expected 50000" % (p, n))
    if not CARD.exists():
        raise SystemExit("missing dataset card: %s" % CARD)
    return m


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-id", default=DEFAULT_REPO)
    ap.add_argument("--token", default=os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN") or "")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    m = verify_local()
    files = ["sft.jsonl", "dpo.jsonl", "manifest.json", "README.md"]
    print("[hf] local dataset verified:", m["total"], "rows | sft", m["files"]["sft"]["bytes"], "B | dpo", m["files"]["dpo"]["bytes"], "B")
    print("[hf] target dataset repo:", a.repo_id, "| files:", ", ".join(files))
    if a.dry_run:
        print("[hf] DRY RUN: nothing uploaded. Provide HF_TOKEN (write access) to upload.")
        return 0
    if not a.token:
        print("[hf] BLOCKED: missing HF token. Set HF_TOKEN or pass --token. Nothing uploaded.")
        return 2
    try:
        from huggingface_hub import HfApi
    except Exception as e:
        print("[hf] BLOCKED: huggingface_hub not installed (%s)" % e)
        return 2
    api = HfApi(token=a.token)
    api.create_repo(a.repo_id, repo_type="dataset", exist_ok=True)
    tmp_card = SRC / "README.md"
    tmp_card.write_text(CARD.read_text(encoding="utf-8"), encoding="utf-8")
    for name in files:
        src = SRC / name if name != "README.md" else tmp_card
        print("[hf] uploading", name, "...")
        api.upload_file(path_or_fileobj=str(src), path_in_repo=name, repo_id=a.repo_id, repo_type="dataset")
    info = api.dataset_info(a.repo_id)
    print("[hf] uploaded:", info.id, "| sha:", getattr(info, "sha", "")[:16])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
