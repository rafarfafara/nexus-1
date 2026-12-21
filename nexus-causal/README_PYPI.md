# nexus-causal

NEXUS-1 Python package: a self-contained deterministic causal engine interface, exact binary structural-causal-model (SCM) worlds, and the public NEXUS-CausalBench v2.0 (legacy), v2.1 (superseded) and v2.2 (corrected) benchmark files.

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
nexus-causal selftest        # worlds solver + v2.0/v2.1/v2.2 dev & answer-masked copies + engine smoke test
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
  - `causal_bench_v2_500.jsonl` — v2.0 **legacy** public dev (500 items, 75 canaries, SHA-256 `b4c805b8…`). Frozen legacy: known Level-4 option-only shortcut (100/100) and Level-3 non-identifiability without abstention.
  - `causal_bench_v2_500_answer_masked.jsonl` — the **same 500 questions** as v2.0 dev with answers removed: **NOT held-out** (answers recoverable from dev).
  - `causal_bench_v2_1_500.jsonl` — v2.1 (superseded): fixed Level-4 option symmetry and Level-3 abstention (16/100 witnesses), but its Level-5 token was publicly derivable from the hidden base (85/85 non-canary L5 items solved by token lookup).
  - `causal_bench_v2_1_500_answer_masked.jsonl` — same v2.1 questions without answers: **NOT held-out**.
  - `causal_bench_v2_2_500.jsonl` — **v2.2 corrected** public dev (500 items): v2.1 Levels 1–4 fixes + hardened Level 5 (unique law per universe with weights/anchor, opaque per-exam tokens not derived from the base, probe values restricted to `[0.15, 0.85]` so the old `value=0` shortcut is rejected, strict 3-probe budget and information-gain experiment-quality metrics).
  - `causal_bench_v2_2_500_answer_masked.jsonl` — same v2.2 questions without answers: **NOT held-out**.
  - `leaderboard.json` — sections `v2` (legacy v2.0 pilot), `v2_1` and `v2_2` (initialized, no fabricated frontier results yet).

## Notes and limits

- **Held-out:** none of the bundled files is a held-out test. True held-out requires fresh questions generated with a private seed (`benchmark/generar_split_privado.py --secret-seed <private>` in the repository, v2.2 Level 5 by default) or new exact SCM worlds (v3 prototype / `benchmark/generar_examen_scm_privado.py --secret-seed <private> --assert-fresh`).
- The 75 renamed-label canary items are an integrity diagnostic, not a scientific capability correction.
- See the repository for full documentation, audit report (`benchmark/audit_v21_report.json`), dataset and DOI.
- License: Apache-2.0.
