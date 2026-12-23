"""Build the arXiv source bundle for the NEXUS-1 preprint.

Copies the LaTeX source, compiled PDF, abstract and metadata into a temporary
staging directory, verifies required contents, and writes a tar.gz ready for
arXiv upload. Does not submit anything; arXiv login/endorsement are manual.

Usage:
  python scripts/build_arxiv_bundle.py [--out release/arxiv_submission]
  python scripts/build_arxiv_bundle.py --check
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRE = ROOT / "preprint"
ARXIV = PRE / "arxiv"
META = ARXIV / "metadata.json"
ABSTRACT = ARXIV / "abstract.txt"
TEX = PRE / "nexus1.tex"
PDF = PRE / "NEXUS-1_Preprint.pdf"
REQUIRED = ("274", "88a6519a", "326ec293", "271.6", "65.5", "311", "10.5281/zenodo.25423451")


def validate_source() -> dict:
    for p in (META, ABSTRACT, TEX, PDF):
        if not p.exists():
            raise SystemExit("missing required file: %s" % p)
    meta = json.loads(META.read_text(encoding="utf-8"))
    for k in ("title", "authors", "primary_category", "abstract_file", "pdf_file", "source_tex", "status"):
        if not meta.get(k):
            raise SystemExit("metadata missing %s" % k)
    if meta["primary_category"] != "cs.AI" or "cs.MA" not in meta.get("cross_list_categories", []):
        raise SystemExit("unexpected arXiv categories")
    tex = TEX.read_text(encoding="utf-8")
    for needle in REQUIRED:
        if needle not in tex:
            raise SystemExit("preprint tex missing required number/string: %s" % needle)
    if "TODO" in tex or "PLACEHOLDER" in tex or "Anonymous submission" in tex:
        raise SystemExit("unresolved placeholder in nexus1.tex")
    abstract = ABSTRACT.read_text(encoding="utf-8").strip()
    if not (800 <= len(abstract) <= 1920):  # arXiv rejects longer abstracts
        raise SystemExit("abstract length out of range: %d" % len(abstract))
    if "NEXUS-1" not in abstract or "50,000" not in abstract or "distinguishable from noise" not in abstract:
        raise SystemExit("abstract missing required honest status/results")
    return meta


def build(out_dir: Path) -> Path:
    meta = validate_source()
    out_dir.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix="nexus_arxiv_stage_"))
    try:
        shutil.copyfile(TEX, stage / "nexus1.tex")
        shutil.copyfile(PDF, stage / "NEXUS-1_Preprint.pdf")
        shutil.copyfile(ABSTRACT, stage / "abstract.txt")
        shutil.copyfile(META, stage / "metadata.json")
        # arXiv-style source tarball (flat files, no nested directories).
        tar_path = out_dir / "nexus1_arxiv_v1.1.tar.gz"
        with tarfile.open(tar_path, "w:gz") as tf:
            for name in ("nexus1.tex", "abstract.txt", "metadata.json"):
                tf.add(stage / name, arcname=name)
        # A copy of the PDF is uploaded separately in the arXiv web form.
        shutil.copyfile(PDF, out_dir / "NEXUS-1_Preprint.pdf")
        shutil.copyfile(TEX, out_dir / "nexus1.tex")
        manifest = {
            "status": "ready_local_not_submitted",
            "title": meta["title"],
            "primary_category": meta["primary_category"],
            "cross_list_categories": meta["cross_list_categories"],
            "files": {
                "tarball": {"name": tar_path.name, "bytes": tar_path.stat().st_size,
                            "sha256": hashlib.sha256(tar_path.read_bytes()).hexdigest()},
                "pdf": {"name": PDF.name, "bytes": PDF.stat().st_size,
                        "sha256": hashlib.sha256(PDF.read_bytes()).hexdigest()},
            },
            "note": "Nothing was submitted. Use preprint/arxiv/ARXIV_SUBMISSION.md for manual steps.",
        }
        (out_dir / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return tar_path
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "release" / "arxiv_submission"))
    ap.add_argument("--check", action="store_true", help="only validate source files")
    a = ap.parse_args()
    if a.check:
        meta = validate_source()
        print("ARXIV BUNDLE SOURCE: OK", {"title": meta["title"][:60], "primary": meta["primary_category"],
                                           "cross": meta["cross_list_categories"], "status": meta["status"]})
        return 0
    tar_path = build(Path(a.out))
    print("[arxiv] built", tar_path, tar_path.stat().st_size, "bytes; nothing submitted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
