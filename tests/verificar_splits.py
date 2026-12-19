"""Verifica la separación dev público / test ciego / clave privada (export_splits.py)."""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))

import export_splits as es  # noqa: E402


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


dev = load(B / "causal_bench_v2_500.jsonl")
blind = load(B / "causal_bench_v2_500_blind.jsonl")
assert len(dev) == 500 and len(blind) == 500
assert {r["id"] for r in dev} == {r["id"] for r in blind}
SECRET = {"answer", "answer_letter", "ground_truth", "is_canary", "canary_alias",
          "item_sha256", "sha256"}
for r in blind:
    assert not (SECRET & set(r.keys())), (r["id"], SECRET & set(r.keys()))
    assert r["split"] == "public_blind"
    body = {k: v for k, v in r.items() if k != "blind_sha256"}
    assert r["blind_sha256"] == es.sha256_text(es.canon(body)), r["id"]
    assert "answer" not in r and "respuesta correcta" not in r["prompt"].lower()

# re-export determinista a un directorio temporal + clave privada
tmp = Path(tempfile.mkdtemp(prefix="nexus_splits_"))
blind2, key2 = tmp / "blind.jsonl", tmp / "key.json"
rep = es.export_splits(B / "causal_bench_v2_500.jsonl", blind2, key2)
assert rep["blind"] == 500 and rep["key"] == 500
assert blind2.read_text(encoding="utf-8") == (B / "causal_bench_v2_500_blind.jsonl").read_text(encoding="utf-8")
key = json.loads(key2.read_text(encoding="utf-8"))
assert key["total"] == 500 and len(key["items"]) == 500
for r in dev:
    k = key["items"][r["id"]]
    assert k["answer"] == r["answer"] and k["answer_letter"] == r["answer_letter"]
    assert k["ground_truth"] == r["ground_truth"]
    assert k["is_canary"] == r["is_canary"]

# run_evals puede evaluar el split ciego combinándolo con la clave privada
re_mod = load_mod("run_evals", B / "run_evals.py")
merged = re_mod.merge_answers(blind, key["items"])
assert len(merged) == 500 and all(r.get("answer") in r["choices"] for r in merged)
assert sum(1 for r in merged if r["is_canary"]) == 75
sample = [r for r in merged if r["nivel"] in (1, 3, 4)][:3]
by_prompt = {r["prompt"]: r for r in sample}
res = re_mod.evaluate_v2(sample, lambda p: by_prompt[p]["choices"][by_prompt[p]["choices"].index(by_prompt[p]["answer"])],
                         provider="mock", model="mock", workers=1)
assert all(x["correct"] for x in res)
# el archivo ciego no contiene la clave privada ni el sha256 del dev completo
raw_blind = (B / "causal_bench_v2_500_blind.jsonl").read_text(encoding="utf-8")
assert rep["dev_sha256"] not in raw_blind
# la clave privada vive fuera de git
assert "benchmark/private/" in (ROOT / ".gitignore").read_text(encoding="utf-8")
print("SPLITS: PASS", {"dev": len(dev), "blind": len(blind), "canaries": 75,
                       "key_private": True, "blind_fields": sorted(blind[0].keys())})
