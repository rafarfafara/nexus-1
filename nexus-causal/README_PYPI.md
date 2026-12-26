# nexus-causal

NEXUS-1 Python package: a self-contained deterministic causal engine interface, exact binary structural-causal-model (SCM) worlds, and the public NEXUS-CausalBench v3 (five-track exact benchmark) plus v2.2/v2.1/v2.0 benchmark files.

No Rust compilation, cloning or network access is required.

## Install

```bash
pip install nexus-causal
```

For a one-line check after install:

```bash
nexus-causal selftest
```

## CLI

```bash
nexus-causal selftest        # worlds solver + v2.0/v2.1/v2.2/v3 dev & answer-masked copies + engine smoke test
nexus-causal demo            # exact solver vs naive conditioning on dev and held-out families
nexus-causal worlds --n 8    # generated exact SCM items (answers hidden unless --with-answers)
nexus-causal bench-info      # bundled benchmark counts, hashes, audit warnings and level breakdown
nexus-causal make --steps 2  # 5-line deterministic engine demo (NEXUS-0)
```

## Python

```python
from nexus_causal import make, generate_items, solver_causal, evaluate

env = make("counterfactual-8m", seed=999)
obs = env.reset()
obs, events, dag = env.step({"co2_ppm": 800})
print(obs, len(events), dag[-1]["equation"] if dag else None)

items = generate_items(24, seed=2026, split="dev")
print(evaluate(items, solver_causal)["accuracy_tol"])
```

## Bundled contents

- `nexus_causal._engine`: minimal deterministic engine (`core` + 23 `modules`, including `m22_reflex`), Apache-2.0, synced from the repository by `scripts/sync_python_package.py`.
- `nexus_causal.worlds`: NEXUS Generalization Challenge v3 prototype (binary SCMs, enumeration-exact ground truth, backdoor/front-door adjustment or abstention).
- `nexus_causal.data`:
  - `causal_bench_v3_1_500.jsonl` (Spanish) and `causal_bench_v3_1_en_500.jsonl` (English), new in 2.1.0 — **v3.1, the default benchmark** (500 items, same worlds and answers in both), with their `_answer_masked.jsonl` copies: **NOT held-out**.
  - `causal_bench_v3_500.jsonl` — v3 public dev, superseded: a naive rule solves its Track 3 (100/100) (500 items = 5 tracks × 100: `qsd_sensitivity`, `scm_ate`, `scm_adjustment`, `observer_strategy`, `probe_pair`; 75 canaries; SHA-256 `52128cbd…`). Fresh worlds/seed, held-out mechanism families in private exams and commit-reveal private exams live in the repository (`benchmark/nexus_v3.py`, `benchmark/generar_examen_v3_privado.py`, `benchmark/NEXUS_V3.md`).
  - `causal_bench_v3_500_answer_masked.jsonl` — same 500 v3 questions without answers: **NOT held-out**.
  - `causal_bench_v2_2_500.jsonl` — **v2.2 corrected** public dev (500 items): v2.1 Levels 1–4 fixes + hardened Level 5 (unique laws, opaque tokens, probes `[0.15, 0.85]`, experiment-quality metrics).
  - `causal_bench_v2_2_500_answer_masked.jsonl` — same v2.2 questions without answers: **NOT held-out**.
  - `causal_bench_v2_1_500.jsonl` / `_answer_masked.jsonl` — v2.1 (superseded: Level-5 token leak); **NOT held-out** masked copy.
  - `causal_bench_v2_500.jsonl` / `_answer_masked.jsonl` — v2.0 frozen legacy; **NOT held-out** masked copy.
  - `leaderboard.json` — sections `v3_1`, `v3_1_en` and `v3` (initialized, no fabricated results), `v2_2` (real 2026-12-21 pilot), `v2_1` and `v2` (legacy v2.0 pilot).

## Notes and limits

- **Held-out:** none of the bundled public files is a held-out test. True held-out requires fresh questions/worlds generated with a private seed (`benchmark/generar_split_privado.py` for v2.2, `benchmark/generar_examen_v3_privado.py --assert-fresh` for v3 with commit-reveal) or new exact SCM worlds.
- The 75 renamed-label canary items are an integrity diagnostic, not a scientific capability correction.
- See the repository for full documentation (`benchmark/NEXUS_V3.md`, `benchmark/PRUEBA_MAXIMA_V2.md`, `benchmark/audit_v21_report.json`), dataset and DOI.
- License: Apache-2.0.
