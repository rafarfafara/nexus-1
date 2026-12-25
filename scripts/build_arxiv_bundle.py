"""Build the arXiv source bundle: the NEXUS-1 preprint by default, or the paper with --paper causalbench.

Copies the LaTeX source, compiled PDF, abstract and metadata into a temporary
staging directory, verifies required contents, and writes a tar.gz ready for
arXiv upload. Does not submit anything; arXiv login/endorsement are manual.

Usage:
  python scripts/build_arxiv_bundle.py [--out release/arxiv_submission]
  python scripts/build_arxiv_bundle.py --check
  python scripts/build_arxiv_bundle.py --paper causalbench   # one .tex file, and the reports in anc/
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


CB_TEX = PRE / "causalbench.tex"
CB_PDF = PRE / "NEXUS-CausalBench_Paper.pdf"
CB_META = ARXIV / "causalbench_metadata.json"
# arXiv shows the files of anc/ next to the paper. These are the reports that its figures come from.
CB_REPORTS = [ROOT / "benchmark" / (n + "_report.json") for n in (
    "audit_v3", "local_models", "reasoning", "neural_attack", "external_audit", "extended_tracks", "agent_envs", "agent_models", "local_bounds")] + [
    ROOT / "realworld" / "causal_cases_report.json"]


def validate_causalbench() -> dict:
    meta, tex = json.loads(CB_META.read_text(encoding="utf-8")), CB_TEX.read_text(encoding="utf-8")
    abstract = (ARXIV / meta["abstract_file"]).read_text(encoding="utf-8").strip()
    if len(abstract.encode()) > 1920:
        raise SystemExit("abstract too long for arXiv: %d" % len(abstract.encode()))
    shown = tex[tex.index("\\noindent Benchmarks"):tex.index("\\end{abstract}")].replace("\\noindent ", "").replace("\\%", "%").replace("{,}", ",").strip()
    if shown != abstract:
        raise SystemExit("the abstract of the paper and causalbench_abstract.txt differ")
    if "\\includegraphics" in tex or "\\input{" in tex:
        raise SystemExit("the paper needs a second file: add it to the bundle")
    title = " ".join(tex[tex.index("\\title{"):tex.index("\\author{")].replace("\\\\", " ").split())
    if any(word not in title for word in meta["title"].split()):
        raise SystemExit("the titles differ: %s" % title)
    for p in [CB_PDF, *CB_REPORTS]:
        if not p.exists():
            raise SystemExit("missing %s" % p)
    return meta


def build_causalbench(out_dir: Path) -> Path:
    meta = validate_causalbench()
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "causalbench_arxiv.tar.gz"
    with tarfile.open(path, "w:gz") as tf:
        tf.add(CB_TEX, arcname="causalbench.tex")
        for p in CB_REPORTS:
            tf.add(p, arcname="anc/" + p.name)
    for p in (CB_PDF, ARXIV / meta["abstract_file"], CB_META):
        shutil.copyfile(p, out_dir / p.name)
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "release" / "arxiv_submission"))
    ap.add_argument("--check", action="store_true", help="only validate source files")
    ap.add_argument("--paper", choices=("nexus1", "causalbench"), default="nexus1")
    a = ap.parse_args()
    if a.paper == "causalbench":
        if a.check:
            print("ARXIV BUNDLE SOURCE: OK", validate_causalbench()["title"])
        else:
            print("[arxiv] built", build_causalbench(Path(a.out)), "; nothing submitted")
        return 0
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
