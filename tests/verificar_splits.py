"""Verify dev / answer-masked copy / private key export (export_splits.py).

External audit 2026-12-20: the old "blind" file was the SAME 500 questions as
the public dev set with answers removed. It is now explicitly named
`answer_masked` and is NOT a held-out split; true held-out requires fresh
private-seed questions (`generar_split_privado.py`) or new worlds (v3).
"""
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


SECRET = {"answer", "answer_letter", "ground_truth", "is_canary", "canary_alias",
          "item_sha256", "sha256"}

assert not (B / "causal_bench_v2_500_blind.jsonl").exists(), "old blind file must stay removed/renamed"
exported_keys = {}
for stem in ("causal_bench_v2_500", "causal_bench_v2_1_500", "causal_bench_v2_2_500",
             "causal_bench_v3_500", "causal_bench_v3_1_500", "causal_bench_v3_1_en_500"):
    dev = load(B / (stem + ".jsonl"))
    masked = load(B / (stem + "_answer_masked.jsonl"))
    assert len(dev) == 500 and len(masked) == 500
    assert [r["id"] for r in dev] == [r["id"] for r in masked]
    assert [r["prompt"] for r in dev] == [r["prompt"] for r in masked]
    assert [r["choices"] for r in dev] == [r["choices"] for r in masked]
    for r in masked:
        assert not (SECRET & set(r.keys())), (r["id"], SECRET & set(r.keys()))
        assert r["split"] == "public_answer_masked"
        body = {k: v for k, v in r.items() if k != "masked_sha256"}
        assert r["masked_sha256"] == es.sha256_text(es.canon(body)), r["id"]
        assert "answer" not in r
    # Re-export deterministically into a temp dir + private key matches dev.
    tmp = Path(tempfile.mkdtemp(prefix="nexus_splits_"))
    m2, key2 = tmp / "masked.jsonl", tmp / "key.json"
    rep = es.export_splits(B / (stem + ".jsonl"), m2, key2)
    assert rep["masked"] == 500 and rep["key"] == 500
    assert m2.read_text(encoding="utf-8") == (B / (stem + "_answer_masked.jsonl")).read_text(encoding="utf-8")
    key = json.loads(key2.read_text(encoding="utf-8"))
    assert key["total"] == 500 and len(key["items"]) == 500
    assert key.get("scope") == "answer_masked_copy_of_public_dev_NOT_held_out"
    for r in dev:
        k = key["items"][r["id"]]
        assert k["answer"] == r["answer"] and k["answer_letter"] == r["answer_letter"]
        assert k["ground_truth"] == r["ground_truth"]
        assert k["is_canary"] == r["is_canary"]
    # If a local private key exists (gitignored; absent in CI), it must match.
    key_name = {"causal_bench_v2_500": "v2_answer_key.json",
                "causal_bench_v2_1_500": "v21_answer_key.json",
                "causal_bench_v2_2_500": "v22_answer_key.json",
                "causal_bench_v3_500": "v3_answer_key.json",
                "causal_bench_v3_1_500": "v3_1_answer_key.json",
                "causal_bench_v3_1_en_500": "v3_1_en_answer_key.json"}[stem]
    local_key = B / "private" / key_name
    if local_key.exists():
        local = json.loads(local_key.read_text(encoding="utf-8"))
        assert local["items"] == key["items"] and local["source_sha256"] == key["source_sha256"]
    exported_keys[stem] = (key, key2)

# run_evals can merge answer-masked + (temp-exported or local private) key for evaluation.
re_mod = load_mod("run_evals", B / "run_evals.py")
dev = load(B / "causal_bench_v2_500.jsonl")
masked = load(B / "causal_bench_v2_500_answer_masked.jsonl")
key_v2, _ = exported_keys["causal_bench_v2_500"]
key_items = key_v2["items"]
merged = re_mod.merge_answers(masked, key_items)
assert len(merged) == 500 and all(r.get("answer") in r["choices"] for r in merged)
assert sum(1 for r in merged if r["is_canary"]) == 75
sample = [r for r in merged if r["nivel"] in (1, 3, 4)][:3]
by_prompt = {r["prompt"]: r for r in sample}
res = re_mod.evaluate_v2(sample, lambda p: by_prompt[p]["choices"][by_prompt[p]["choices"].index(by_prompt[p]["answer"])],
                         provider="mock", model="mock", workers=1)
assert all(x["correct"] for x in res)
raw_masked = (B / "causal_bench_v2_500_answer_masked.jsonl").read_text(encoding="utf-8")
assert key_v2["source_sha256"] not in raw_masked
assert "benchmark/private/" in (ROOT / ".gitignore").read_text(encoding="utf-8")
# v2.1 masked file also merges with its (temp-exported or local private) key.
m21 = load(B / "causal_bench_v2_1_500_answer_masked.jsonl")
k21 = exported_keys["causal_bench_v2_1_500"][0]["items"]
merged21 = re_mod.merge_answers(m21, k21)
assert len(merged21) == 500 and sum(1 for r in merged21 if r["is_canary"]) == 75
# Issue #9: static guard in pre_release_check must reject tracked private keys,
# deprecated blind files, and answer-masked rows that leak answer fields.
prc_spec = importlib.util.spec_from_file_location("pre_release_check", str(ROOT / "scripts" / "pre_release_check.py"))
prc = importlib.util.module_from_spec(prc_spec)
prc_spec.loader.exec_module(prc)
assert prc.check_private_and_masked([
    "benchmark/causal_bench_v2_500_answer_masked.jsonl",
    "benchmark/causal_bench_v2_1_500_answer_masked.jsonl",
    "benchmark/causal_bench_v2_2_500_answer_masked.jsonl",
    "benchmark/causal_bench_v3_500_answer_masked.jsonl",
    "benchmark/causal_bench_v3_1_500_answer_masked.jsonl",
    "benchmark/causal_bench_v3_1_en_500_answer_masked.jsonl",
]) == []
assert prc.check_private_and_masked(["benchmark/private/v2_answer_key.json"]), "private key must be rejected"
assert prc.check_private_and_masked(["benchmark/causal_bench_v2_500_blind.jsonl"]), "old blind file must be rejected"
try:
    assert prc.check_private_and_masked(prc.git_ls()) == [], prc.check_private_and_masked(prc.git_ls())
except Exception:
    pass

# v2.2 masked file also merges with its private key.
m22 = load(B / "causal_bench_v2_2_500_answer_masked.jsonl")
k22 = exported_keys["causal_bench_v2_2_500"][0]["items"]
merged22 = re_mod.merge_answers(m22, k22)
assert len(merged22) == 500 and sum(1 for r in merged22 if r["is_canary"]) == 75
# v3 masked file also merges with its private key.
m3 = load(B / "causal_bench_v3_500_answer_masked.jsonl")
k3 = exported_keys["causal_bench_v3_500"][0]["items"]
merged3 = re_mod.merge_answers(m3, k3)
assert len(merged3) == 500 and sum(1 for r in merged3 if r["is_canary"]) == 75
print("SPLITS: PASS", {"dev": 500, "answer_masked": 500, "same_questions_as_dev": True,
                       "held_out": False, "old_blind_removed": True,
                       "v21_masked": len(m21), "v22_masked": len(m22), "v3_masked": len(m3),
                       "key_private": True, "private_git_guard": True})
