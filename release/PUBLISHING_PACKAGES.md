# Publishing the packages and the 50k-trace dataset

**Status as of 2026-12-19:** everything below is **built and verified locally**, but **nothing was uploaded** because the build environment had no PyPI, crates.io or Hugging Face credentials. Do not describe these artifacts as published until the commands below succeed and the registry pages exist.

## 1. Python package — `nexus-causal` 1.0.0 (PyPI)

- Source: `nexus-causal/` (wheel `nexus_causal-1.0.0-py3-none-any.whl`, 608,821 B locally; 107 entries; vendored `_engine/core`, `_engine/modules`, `worlds.py`, `data/*.jsonl`, CLI entry point).
- Local verification (already PASS): `python tests/verificar_packaging.py` builds the wheel, installs it into an isolated temp target, imports it from outside the repository and runs `nexus-causal selftest` and `nexus-causal demo`.
- Name availability checked on 2026-12-19: `https://pypi.org/pypi/nexus-causal/json` returned 404 (available).

```bash
cd nexus-causal
python -m pip install --upgrade build twine
python scripts/../scripts/sync_python_package.py --check 2>/dev/null || (cd .. && python scripts/sync_python_package.py --check)
python -m build
twine check dist/*
# needs a PyPI API token (never commit it):
TWINE_USERNAME=__token__ TWINE_PASSWORD=<pypi-token> twine upload dist/*
```

Alternative: configure PyPI **Trusted Publishing** for this GitHub repository + workflow `release-packages.yml` + environment `pypi`, then run the workflow on tag `v*` (no token stored in GitHub).

## 2. Rust crate — `nexus1-core` 1.0.0 (crates.io)

- Source: `nexus-core/` (library name `nexus_core`; C ABI + WASM).
- **Name note:** `nexus-core` on crates.io is already taken by an unrelated crate (version `0.0.1-alpha`). The official NEXUS-1 crate is therefore `nexus1-core`; `https://crates.io/api/v1/crates/nexus1-core` returned 404 on 2026-12-19 (available). The library/artifact name stays `nexus_core` so `nexus_core.dll` / `nexus_core.wasm` paths are unchanged.
- Local verification (already PASS): `cargo package --allow-dirty` in `nexus-core/` (22 files, 23,492 B `.crate`, verifies by compiling).

```bash
cd nexus-core
cargo package --allow-dirty
# needs a crates.io API token with publish rights for nexus1-core:
cargo publish --token <crates-token>
```

Alternative: add repository secret `CARGO_REGISTRY_TOKEN` and run the `release-packages.yml` workflow.

## 3. Hugging Face dataset — 50,000 causal SFT/DPO traces

- Full local files (gitignored): `release/training/nexus_causal_50k/sft.jsonl` (56,111,241 B) and `dpo.jsonl` (78,515,140 B), 50,000 rows each; tracked manifest/preview/card.
- Local verification (already PASS): `python tests/verificar_traces_50k.py` (hashes, counts, exact answers, SCM recomputation) and `python scripts/upload_hf_causal_50k.py --dry-run` (validates files + target repo, uploads nothing).
- Target repo: `rafaaaa121212/nexus-causal-traces-50k` (does not exist yet; created on upload).

```bash
HF_TOKEN=<hf-write-token> python scripts/upload_hf_causal_50k.py --repo-id rafaaaa121212/nexus-causal-traces-50k
```

This uploads `sft.jsonl`, `dpo.jsonl`, `manifest.json` and `README.md` (from `CAUSAL_50K_HF_CARD.md`) with YAML configs `sft` and `dpo`.

## 4. GitHub Pages / CI

- Pages is served from `main` `/docs`; pushing `docs/index.html` + `docs/assets/nexus_core.wasm` updates the live demo automatically.
- Workflows added: `.github/workflows/ci.yml`, `leaderboard-verify.yml`, `release-packages.yml`. They run once pushed; no secrets are embedded in the repository.
- Nothing in this file sends emails or posts to social media. The endorsement and workshop drafts in `release/outreach/` are **not sent**; sending them is a manual author action.
