# nexus1-core (library name `nexus_core`)

Rust reference core of **NEXUS-1**: deterministic SplitMix64/SHA-256 RNG forks, qsd pressure, CausalDAG analysis, meta-QSD, structural power hashes and a compact WebAssembly "Live World" bifurcation demo. Zero external dependencies.

> **crates.io name:** the crate name `nexus-core` is already taken on crates.io by an unrelated project. The official NEXUS-1 crate is therefore published as **`nexus1-core`** (Rust library name `nexus_core`; C ABI/DLL file `nexus_core.dll`, WASM file `nexus_core.wasm`).

## Add as a dependency

```toml
[dependencies]
nexus1-core = "1.0.0"
```

```rust
use nexus_core::rng::Rng;
let mut r = Rng::new(999);
let child = r.fork("repro:42:1000");
println!("{}", child.clone().next_f01());
```

## C ABI

`crate-type = ["rlib", "cdylib"]` exposes stable `extern "C"` exports (`nexus_rng_*`, `nexus_qsd_and`, `nexus_metaqsd_*`, `nexus_power_*`, `nexus_dag_*`, `nexus_wasm_*`). See `src/ffi.rs` and `src/wasm_demo.rs`.

## Build and test

```bash
cargo build --release
cargo test --release
# browser WebAssembly demo (no wasm-bindgen needed):
rustup target add wasm32-unknown-unknown
cargo build --target wasm32-unknown-unknown --release   # target/.../nexus_core.wasm
```

The repository's `scripts/build_wasm.py` copies the wasm artifact into `docs/assets/nexus_core.wasm` for GitHub Pages; `scripts/wasm_selftest.mjs` validates it under Node.

## WASM exports used by the browser world

- `nexus_wasm_version() -> u32` (0x00010000 for 1.0.0)
- `nexus_wasm_crisis_count() -> u32` (6)
- `nexus_wasm_alloc(len) -> *mut f64`, `nexus_wasm_free(ptr, len)`
- `nexus_wasm_simulate(seed, crisis_id, crisis_year, horizon, out, out_cap) -> u32`: writes `horizon × 10` f64 values (year, baseline stability/energy/institutions/pressure, crisis branch values, L1 divergence). Deterministic common random numbers; baseline and crisis branches coincide before `crisis_year`.

## License

Apache-2.0.
