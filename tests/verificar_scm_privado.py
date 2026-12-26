"""Verify fresh private v3 SCM exam generator (issues #2/#4)."""
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))

spec = importlib.util.spec_from_file_location("scm_priv", str(B / "generar_examen_scm_privado.py"))
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)
import causal_worlds as cw  # noqa: E402

SEED = 918273645
tmp = Path(tempfile.mkdtemp(prefix="nexus_scm_exam_"))
exam1, key1, rep1 = tmp / "exam.jsonl", tmp / "key.json", tmp / "report.json"
r = subprocess.run([sys.executable, str(B / "generar_examen_scm_privado.py"),
                    "--allow-weak-seed", "--secret-seed", str(SEED), "--n", "24",
                    "--out", str(exam1), "--key-out", str(key1), "--report", str(rep1),
                    "--assert-fresh"], cwd=str(ROOT), capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
assert r.returncode == 0 and "frescura verificada" in r.stdout, (r.returncode, r.stdout[-500:], r.stderr[-500:])

rows = [json.loads(l) for l in exam1.read_text(encoding="utf-8").splitlines() if l.strip()]
key = json.loads(key1.read_text(encoding="utf-8"))
assert len(rows) == 24 and key["n"] == 24 and len(key["items"]) == 24
assert key["scope"] == "fresh_private_scm_heldout_worlds_NOT_public"
assert key["split"] == "private_scm_heldout" and key["secret_seed"] == SEED
assert key["exam_sha256"] == hashlib.sha256(exam1.read_bytes()).hexdigest()
exam_text = exam1.read_text(encoding="utf-8")
assert "secret_seed" not in exam_text
for row in rows:
    assert row["split"] == "private_scm_heldout"
    for k in ("e_do0_true", "e_do1_true", "ate_true"):
        assert k not in row, (row["id"], k)
        assert k in key["items"][row["id"]]
    assert row["template"] in cw.TEMPLATES and row["family"] in cw.ALL_FAMILIES
    # La verdad de la clave coincide con regenerar el SCM exacto.
    idx = rows.index(row)
    ref = cw.generate_items(24, seed=SEED, families=cw.ALL_FAMILIES, split="private_scm_heldout")[idx]
    assert ref["id"] == row["id"]
    for k in ("e_do0_true", "e_do1_true", "ate_true"):
        assert abs(float(key["items"][row["id"]][k]) - float(ref[k])) < 1e-12
assert any(not row["identifiable"] for row in rows)
assert any(row["identifiable"] for row in rows)
# Determinismo: misma semilla -> mismo examen/clave; semilla distinta -> distinto examen.
r2 = subprocess.run([sys.executable, str(B / "generar_examen_scm_privado.py"),
                     "--allow-weak-seed", "--secret-seed", str(SEED), "--n", "24",
                     "--out", str(tmp / "exam2.jsonl"), "--key-out", str(tmp / "key2.json")],
                    cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r2.returncode == 0
assert (tmp / "exam2.jsonl").read_text(encoding="utf-8") == exam_text
assert json.loads((tmp / "key2.json").read_text(encoding="utf-8"))["items"] == key["items"]
r3 = subprocess.run([sys.executable, str(B / "generar_examen_scm_privado.py"),
                     "--allow-weak-seed", "--secret-seed", str(SEED + 1), "--n", "24",
                     "--out", str(tmp / "exam3.jsonl"), "--key-out", str(tmp / "key3.json")],
                    cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r3.returncode == 0
rows3 = [json.loads(l) for l in (tmp / "exam3.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
assert not ({x["id"] for x in rows} & {x["id"] for x in rows3})
# El examen no reutiliza mundos de la referencia pública eval_heldout/dev.
assert sp.check_fresh(rows) == []
# El reporte es consistente.
rep = json.loads(rep1.read_text(encoding="utf-8"))
assert rep["n"] == 24 and rep["identifiable"] + rep["unidentifiable"] == 24
assert sum(rep["templates"].values()) == 24 and sum(rep["families"].values()) == 24
# n inválido falla explícitamente.
try:
    sp.build_exam(SEED, 0)
    raise AssertionError("n=0 must fail")
except SystemExit:
    pass
print("PRIVATE SCM EXAM: PASS", {"n": 24, "exam_sha": rep["exam_sha256"][:16],
                                 "identifiable": rep["identifiable"],
                                 "unidentifiable": rep["unidentifiable"],
                                 "fresh_worlds": True})
