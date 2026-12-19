# nexus-causal

NEXUS-1 Python package: a self-contained deterministic causal engine interface, exact binary structural-causal-model (SCM) worlds, and the public NEXUS-CausalBench v2 files.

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
nexus-causal selftest        # worlds solver + 500 dev / 500 blind items + engine smoke test
nexus-causal demo            # exact solver vs naive conditioning on dev and held-out families
nexus-causal worlds --n 8    # generated exact SCM items (answers hidden unless --with-answers)
nexus-causal bench-info      # bundled benchmark counts, hashes and level breakdown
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
- `nexus_causal.data`: `causal_bench_v2_500.jsonl` (public dev with answers, 500 items, 75 canaries, SHA-256 `b4c805b8…`), `causal_bench_v2_500_blind.jsonl` (blind, answers withheld), `leaderboard.json`.

## Notes and limits

- The public dev set is for development. Use the blind split with the private answer key or a Live Seed exam for held-out scoring; the 75 canaries are an integrity check, not a capability correction.
- World formulas follow the NEXUS-1 preprint / README. See the repository for full documentation, dataset and DOI.
- License: Apache-2.0.
