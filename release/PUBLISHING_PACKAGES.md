# Publishing the packages and the 50k-trace dataset

**Status as of 2026-12-19 (updated after the user's explicit approval + tokens):**

| Artifact | Status | Link |
|---|---|---|
| Python `nexus-causal` 2.0.0 (v3 + v2.2 datasets + audit notes; 1.2.0 and 1.1.0 also published) | ✅ **Published on PyPI** (sdist + wheel; isolated install from PyPI passed `nexus-causal selftest`) | <https://pypi.org/project/nexus-causal/2.0.0/> |
| HF benchmark dataset (v3 + v2.2/v2.1/v2.0 configs + answer-masked copies + public pilot traces) | ✅ **Published** (datasets-server verified: `v3` and `v3_answer_masked` = 500 rows each) | <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2> |
| HF dataset 50k traces | ✅ **Published** (`sft` and `dpo` configs, datasets-server verified: 50,000 rows each) | <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-traces-50k> |
| Rust crate `nexus1-core` 1.0.0 | ⚠️ **Packaged and token accepted; publication blocked by crates.io account e-mail verification** (HTTP 400: "A verified email address is required to publish crates") | verify e-mail at <https://crates.io/settings/profile>, then run the command below |
| GitHub Pages / WASM | ✅ Live | <https://rafarfafara.github.io/nexus-1/> |

**Prepared on 2026-12-23, NOT published yet:** `nexus-causal` 2.1.0 (adds v3.1 in Spanish and English) and the Hugging Face update (v3.1 configs, corrected 50k trace card). Hugging Face: `python scripts/upload_hf_updates.py` compares, `HF_TOKEN=... python scripts/upload_hf_updates.py --upload` publishes. PyPI: section 1 below.

No token is stored in the repository. Do not print or commit tokens.

## 1. Python package — `nexus-causal` 1.1.0 (PyPI) — DONE

> **2026-12-21:** `nexus-causal 1.2.0` (adds v2.2 dev/answer-masked datasets + `bench-info` v2.2 audit notes) was **published on PyPI** at https://pypi.org/project/nexus-causal/1.2.0/ (sdist + wheel; isolated wheel install + `selftest` PASS with v2.2 items). Benchmark dataset HF card/files also updated with v2.2 configs.
>
> **2026-12-21 (later):** `nexus-causal 2.0.0` (adds v3 dev/answer-masked datasets; 500 items = five 100-item tracks; sha256 `52128cbd...`) was **published on PyPI** at https://pypi.org/project/nexus-causal/2.0.0/ (sdist + wheel; verified from PyPI). The HF benchmark dataset was updated with `v3` and `v3_answer_masked` configs (500 rows each, datasets-server verified), `NEXUS_V3.md`, updated card and v2.2 public pilot traces.

- Source: `nexus-causal/` (vendored `_engine/core`, `_engine/modules`, `worlds.py`, `data/*.jsonl`, CLI).
- Published versions: 1.0.0 (initial), 1.1.0 (2026-12-20 audit corrections: v2.1 files, `answer_masked` naming, `held_out: false` warnings), 1.2.0 (v2.2 datasets) and **2.0.0** (v3 + v2.2 datasets); published files include `nexus_causal-2.0.0-py3-none-any.whl` and `.tar.gz`.
- Verified: `twine check` PASS; `pip install --no-deps --target <tmp> nexus-causal==1.1.0` from PyPI + `python -m nexus_causal.cli selftest` PASS.
- To publish a future version: bump `nexus-causal/pyproject.toml`, run `python tests/verificar_packaging.py`, `python -m build`, `twine upload` (or configure Trusted Publishing with `release-packages.yml`).

## 2. Rust crate — `nexus1-core` 1.0.0 (crates.io) — PENDING VERIFIED E-MAIL

- Source: `nexus-core/` (library name `nexus_core`; C ABI + WASM).
- **Name note:** `nexus-core` on crates.io is already taken by an unrelated crate (`0.0.1-alpha`); the official NEXUS-1 crate is `nexus1-core`, available on 2026-12-19. Library/artifact names stay `nexus_core` (`nexus_core.dll`, `nexus_core.wasm`).
- Verified locally: `cargo package --allow-dirty` PASS (22 files, 23,492 B `.crate`, compiled during verify).
- Publish attempt reached crates.io and the token was accepted, then the registry returned **HTTP 400: "A verified email address is required to publish crates to crates.io. Visit https://crates.io/settings/profile to set and verify your email address."**
- After the account e-mail is verified (manual author step):

```bash
cd nexus-core
cargo publish --manifest-path Cargo.toml --allow-dirty
# or with CARGO_REGISTRY_TOKEN set in the environment
```

Alternative: store `CARGO_REGISTRY_TOKEN` as a repository secret and run `release-packages.yml`.

## 3. Hugging Face dataset — 50,000 causal SFT/DPO traces — DONE

- Published at <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-traces-50k>.
- Files: `sft.jsonl` (56,111,241 B), `dpo.jsonl` (78,515,140 B), `manifest.json`, `README.md` (YAML configs `sft` and `dpo`).
- The benchmark dataset repo <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2> was updated on 2026-12-20: added `causal_bench_v2_1_500.jsonl` and both `answer_masked` files, deleted the misnamed `causal_bench_v2_500_blind.jsonl`, and uploaded the four public pilot traces under `public_pilot_traces_2026-12-19/`. Its README explicitly states answer-masked copies are NOT held-out.
- datasets-server `info` verified both configs: `sft` 50,000 examples, `dpo` 50,000 examples; `pending: []`, `failed: []`.
- Local source files remain gitignored under `release/training/nexus_causal_50k/`; tracked manifest/preview/card are in `release/training/CAUSAL_50K_*`.

## 4. GitHub Pages / CI

- Pages is served from `main` `/docs`; the live page includes the WASM live world tab (4), the real canary curve SVG and the updated leaderboard links.
- Workflows: `.github/workflows/ci.yml`, `leaderboard-verify.yml`, `release-packages.yml`. No secrets are embedded in the repository.
- Endorsement and workshop drafts in `release/outreach/` remain **NOT SENT**; arXiv submission is manual (see `preprint/arxiv/ARXIV_SUBMISSION.md`).
