"""Verifica el prototipo NEXUS Generalization Challenge (causal_worlds.py)."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))

spec = importlib.util.spec_from_file_location("causal_worlds", str(B / "causal_worlds.py"))
cw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cw)

# 1) Familias separadas dev vs held-out y plantillas bien definidas
assert not (set(cw.DEV_FAMILIES) & set(cw.EVAL_FAMILIES))
assert set(cw.DEV_FAMILIES) | set(cw.EVAL_FAMILIES) == set(cw.ALL_FAMILIES)
assert set(cw.TEMPLATES) == set(cw.TEMPLATE_SPECS)
assert cw.IDENTIFIABLE["latent_confounder"] is False
assert cw.IDENTIFIABLE["frontdoor"] is True

# 2) Ítems: distribución observacional válida, ground truth exacto y sin latentes filtradas
for split, fams in (("dev", cw.DEV_FAMILIES), ("eval_heldout", cw.EVAL_FAMILIES)):
    items = cw.generate_items(16, seed=11, families=fams, split=split)
    assert len(items) == 16
    for it in items:
        assert it["family"] in fams and it["template"] in cw.TEMPLATES
        assert it["split"] == split
        assert abs(sum(r["p"] for r in it["obs_joint"]) - 1.0) < 1e-8, it["id"]
        assert all(0.0 <= r["p"] <= 1.0 for r in it["obs_joint"])
        for lat in it["latent_nodes"]:
            assert lat not in it["observed_nodes"]
            assert all(lat not in (e[0], e[1]) for e in it["observed_dag"])
        # el ground truth coincide con recalcular el SCM
        scm = cw.build_scm(it["template"], it["family"], int(cw.hkey("nexus-gen-v3-item", 11, split, items.index(it))[:16], 16))
        te = cw.true_effects(scm)
        assert abs(te["ate"] - it["ate_true"]) < 1e-9, it["id"]
        assert -1.0 <= it["ate_true"] <= 1.0

# 3) Determinismo y frescura
a1 = cw.generate_items(12, seed=5, families=cw.DEV_FAMILIES, split="dev")
a2 = cw.generate_items(12, seed=5, families=cw.DEV_FAMILIES, split="dev")
a3 = cw.generate_items(12, seed=6, families=cw.DEV_FAMILIES, split="dev")
assert [x["id"] for x in a1] == [x["id"] for x in a2]
assert not ({x["id"] for x in a1} & {x["id"] for x in a3})
ev = cw.generate_items(12, seed=5, families=cw.EVAL_FAMILIES, split="eval_heldout")
assert not ({x["id"] for x in a1} & {x["id"] for x in ev})

# 4) Solver causal: exacto en familias dev y held-out, abstiene en no identificables
items = cw.generate_items(32, seed=2026, families=cw.ALL_FAMILIES, split="dev")
mc = cw.evaluate(items, cw.solver_causal)
assert mc["accuracy_tol"] == 1.0, mc
assert mc["max_abs_err"] < 1e-9, mc
assert mc["abstention_rate_unidentifiable"] == 1.0 and mc["overconfident_unidentifiable"] == 0, mc
assert mc["abstained_identifiable"] == 0, mc

# 5) Baseline ingenuo sesgado en confounder/frontdoor
ident = [it for it in items if it["identifiable"]]
conf = [it for it in ident if it["template"] in ("confounder", "frontdoor")]
mn = cw.evaluate(conf, cw.solver_naive)
assert mn["mae_do"] > 0.03, mn
assert mn["accuracy_tol"] < mc["accuracy_tol"], (mn["accuracy_tol"], mc["accuracy_tol"])

# 6) CLI --selftest y --demo
r = subprocess.run([sys.executable, str(B / "causal_worlds.py"), "--selftest"],
                   cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0 and "GENERALIZATION SELFTEST: PASS" in r.stdout, (r.returncode, r.stdout[-400:], r.stderr[-400:])
r2 = subprocess.run([sys.executable, str(B / "causal_worlds.py"), "--demo", "--n", "16"],
                    cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r2.returncode == 0, (r2.returncode, r2.stderr[-400:])
assert "causal_auto" in r2.stdout and "heldout(inhibitory,interaction)" in r2.stdout and "naive_conditioning" in r2.stdout
print("GENERALIZATION V3 PROTOTYPE: PASS", {
    "items": len(items), "causal_accuracy_tol": mc["accuracy_tol"],
    "causal_max_abs_err": mc["max_abs_err"],
    "abstention_unidentifiable": mc["abstention_rate_unidentifiable"],
    "naive_confounded_mae": round(mn["mae_do"], 4)})
