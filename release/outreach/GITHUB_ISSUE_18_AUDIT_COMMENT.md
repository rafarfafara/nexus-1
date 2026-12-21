# Draft comment for GitHub issue #18 (Break-the-Bench) — NOT POSTED

**Status:** draft only. Posting a comment is an external action and requires the author's explicit approval in the same turn.

---

**Audit update (2026-12-20): v2.1 released; v2.0 frozen legacy**

An external reviewer (anonymous; relayed through a community reviewer) audited the public artifacts. We reproduced all findings locally and addressed them in **NEXUS-CausalBench v2.1** (`benchmark/causal_bench_v2_1_500.jsonl`, fresh master seed 20261220). v2.0 stays frozen as legacy so existing results remain reproducible.

1. **The old "blind" file was not held-out.** It repeated the same 500 public dev questions; answers were recoverable from dev. Renamed to `causal_bench_v2_500_answer_masked.jsonl` (split `public_answer_masked`, hash field `masked_sha256`), explicitly documented as **NOT held-out** in README/paper/dataset card; the HF `blind_test` config was removed. True held-out = fresh private-seed exam (`benchmark/generar_split_privado.py --secret-seed <private>`) or v3 exact SCM worlds.
2. **v2.0 Level 4 had a 100/100 option-only shortcut** (including 15/15 canaries) that ignored the world history. v2.1 gives all four options the same syntax, includes `sin_evento; none` in every item, uses three distinct years for dated options, and uses the other two strategies as decoys. All tested option-only heuristics now fall to chance (max 0.25). Regression: `benchmark/audit_shortcuts.py` + `tests/verificar_ataques.py`.
3. **v2.0 Level 3 was underdetermined with no abstention option.** v2.1 offers three scenarios plus `no_alcanza_la_informacion`; 16/100 items have a verified alternative law that matches all displayed observations (6 decimals) but changes the winning scenario, so abstention is correct. Witnesses are stored in `ground_truth.ambiguity_witness`. Note: witness search proves ambiguity for those 16 but is not a uniqueness proof for the other 84.
4. **Pilot leaderboard presentation.** Raw pilot traces are now public in `benchmark/traces/public_pilot_2026-12-19/` (and on Hugging Face); the leaderboard shows N and states that N=170/50 pilot subsets are not a single cross-model ranking. v2.0 pilot is legacy; v2.1 has no frontier leaderboard yet due to free-tier quotas.

Reproduce: `python benchmark/audit_shortcuts.py --json benchmark/audit_v21_report.json` and `python tests/verificar_ataques.py`.

**Still open:** v2.1 frontier/held-out runs, v3 exact-SCM worlds, and new shortcut reports against v2.1. If you find a shortcut in v2.1, please open an issue with a minimal reproducer; verified reports with consent go in the Hall of Fame (BOUNTY.md).
