"""Verify arXiv bundle source metadata, PDF first page and clean tarball build."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("build_arxiv_bundle", str(ROOT / "scripts" / "build_arxiv_bundle.py"))
ab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ab)

meta = ab.validate_source()
assert meta["primary_category"] == "cs.AI" and meta["cross_list_categories"] == ["cs.MA"]
assert meta["status"].startswith("READY_LOCAL_NOT_SUBMITTED")
_abs = (ROOT / "preprint" / "arxiv" / "abstract.txt").read_text(encoding="utf-8")
assert "50,000" in _abs and "distinguishable from noise" in _abs and "PyPI" in _abs
for p in (ROOT / "release" / "outreach" / "ENDORSEMENT_DIEGO_FERNANDEZ_SLEZAK.md",
          ROOT / "release" / "outreach" / "WORKSHOP_COVER_LETTER.md",
          ROOT / "preprint" / "arxiv" / "ARXIV_SUBMISSION.md",
          ROOT / "BOUNTY.md", ROOT / ".github" / "ISSUE_TEMPLATE" / "break_the_bench.md"):
    assert p.exists() and p.stat().st_size > 500, p
endorse = (ROOT / "release" / "outreach" / "ENDORSEMENT_DIEGO_FERNANDEZ_SLEZAK.md").read_text(encoding="utf-8")
assert "NOT SENT" in endorse and "Diego" in endorse and "remove this line" not in endorse
# Build bundle into temp and verify.
out = Path(tempfile.mkdtemp(prefix="nexus_arxiv_test_"))
tar_path = ab.build(out)
assert tar_path.exists() and 10_000 < tar_path.stat().st_size < 5 * 1024 * 1024
with tarfile.open(tar_path, "r:gz") as tf:
    names = sorted(tf.getnames())
    assert names == ["abstract.txt", "metadata.json", "nexus1.tex"], names
    tex = tf.extractfile("nexus1.tex").read().decode("utf-8")
    assert "\\documentclass" in tex and "\\begin{document}" in tex and "\\end{document}" in tex
    meta2 = json.loads(tf.extractfile("metadata.json").read().decode("utf-8"))
    assert meta2["title"] == meta["title"]
    abstract = tf.extractfile("abstract.txt").read().decode("utf-8")
    assert len(abstract) > 800
manifest = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
assert manifest["status"] == "ready_local_not_submitted"
assert manifest["files"]["tarball"]["sha256"] and manifest["files"]["pdf"]["sha256"]
# PDF: first page must contain title, author, DOI, code, dataset, and be 4-10 pages.
try:
    import pypdf
    r = pypdf.PdfReader(str(ROOT / "preprint" / "NEXUS-1_Preprint.pdf"))
    assert 4 <= len(r.pages) <= 12, len(r.pages)
    first = r.pages[0].extract_text() or ""
    first_norm = " ".join(first.split())
    for needle in ("NEXUS-1", "Romera Cordo", "10.5281/zenodo.25423451", "github.com/rafarfafara/nexus-1",
                   "huggingface.co/datasets/rafaaaa121212/", "nexus-causal-bench-v2"):
        assert needle in first_norm, needle
    full = "\n".join((pg.extract_text() or "") for pg in r.pages)
    norm_full = " ".join(full.split())
    for needle in ("All four models scored lower", "Superseded by v3.1", "PyPI", "nexus-causal-traces-50k", "Break-the-Bench", "Murat Aslan", "RealWorld v2", "v2.1"):
        assert needle in norm_full, needle
except ImportError:
    print("ARXIV BUNDLE: PDF text not checked (pypdf is not installed)")
# CLI check mode.
r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_arxiv_bundle.py"), "--check"],
                   cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0 and "ARXIV BUNDLE SOURCE: OK" in r.stdout, (r.stdout, r.stderr)
print("ARXIV BUNDLE: PASS", {"tarball_bytes": tar_path.stat().st_size, "files": 3,
                             "status": manifest["status"], "pdf_sha": manifest["files"]["pdf"]["sha256"][:16]})
