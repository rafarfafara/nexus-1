//! Live World demo for the browser (WebAssembly) and native tests.
//!
//! A compact deterministic world driven by the same SplitMix64/SHA-256 RNG
//! fork contract and qsd pressure primitive used by the rest of nexus-core.
//! Two branches start from identical state and common random numbers; a crisis
//! is injected at `crisis_year` only in the second branch. The divergence is
//! therefore attributable to the intervention, not to sampling noise.

use crate::qsd;
use crate::rng::Rng;
use std::collections::BTreeMap;

pub const CRISIS_COUNT: u32 = 6;
pub const COLS: usize = 10;
pub const VERSION: u32 = 0x0001_0000; // 1.0.0

#[derive(Clone, Copy)]
struct State {
    stability: f64,
    energy: f64,
    institutions: f64,
    reflexivity: f64,
}

#[derive(Clone, Copy)]
struct Crisis {
    energy_drift: f64,
    inst_drift: f64,
    stability_drift: f64,
    reflex_drift: f64,
    energy_jump: f64,
    inst_jump: f64,
    stability_jump: f64,
}

fn crisis(id: u32) -> Crisis {
    // Persistent per-year drifts plus a one-off jump at the crisis year.
    match id {
        0 => Crisis { energy_drift: -0.028, inst_drift: -0.004, stability_drift: -0.008, reflex_drift: 0.004, energy_jump: -0.18, inst_jump: 0.0, stability_jump: -0.05 }, // energy shock
        1 => Crisis { energy_drift: -0.006, inst_drift: -0.024, stability_drift: -0.011, reflex_drift: 0.005, energy_jump: 0.0, inst_jump: -0.16, stability_jump: -0.07 }, // institutional collapse
        2 => Crisis { energy_drift: -0.010, inst_drift: -0.006, stability_drift: -0.020, reflex_drift: 0.004, energy_jump: -0.06, inst_jump: -0.02, stability_jump: -0.12 }, // pandemic
        3 => Crisis { energy_drift: -0.034, inst_drift: -0.008, stability_drift: -0.010, reflex_drift: 0.006, energy_jump: -0.22, inst_jump: -0.02, stability_jump: -0.08 }, // solar flare
        4 => Crisis { energy_drift: 0.020, inst_drift: 0.004, stability_drift: 0.007, reflex_drift: 0.002, energy_jump: 0.12, inst_jump: 0.03, stability_jump: 0.05 },   // resource boom
        _ => Crisis { energy_drift: -0.006, inst_drift: -0.010, stability_drift: -0.008, reflex_drift: 0.022, energy_jump: -0.02, inst_jump: -0.04, stability_jump: -0.06 }, // observer contact
    }
}

fn clamp01(x: f64) -> f64 {
    qsd::clamp(x)
}

fn noise(seed: u64, year: u32, channel: &str) -> f64 {
    // Common random numbers for both branches: same seed + year + channel.
    let salt = format!("wasm-world:{}:{}", year, channel);
    let mut r = Rng::new(seed).fork(&salt);
    (r.next_f01() - 0.5) * 0.012
}

fn pressure(s: &State) -> f64 {
    let mut f = BTreeMap::new();
    f.insert("stability".to_string(), s.stability);
    f.insert("energy".to_string(), s.energy);
    f.insert("institutions".to_string(), s.institutions);
    f.insert("calm".to_string(), 1.0 - 0.5 * s.reflexivity);
    let resilience = qsd::pressure(0.92, &f, "and", &[], 0.0, None, 1.0, "instant", 0.5).p;
    1.0 - resilience
}

fn step(seed: u64, year: u32, prev: &State, shock: Option<Crisis>, since_crisis: u32) -> State {
    let p = pressure(prev);
    let mut s = prev.stability
        + 0.055 * (0.62 - prev.stability)
        + 0.080 * (prev.energy - 0.50)
        + 0.050 * (prev.institutions - 0.50)
        - 0.030 * prev.reflexivity
        + noise(seed, year, "stability");
    let mut e = prev.energy
        + 0.070 * (0.60 - prev.energy)
        + 0.040 * (prev.stability - 0.50)
        - 0.020 * prev.reflexivity
        - 0.060 * (p - 0.35).max(0.0)
        + noise(seed, year, "energy");
    let mut i = prev.institutions
        + 0.045 * (0.62 - prev.institutions)
        + 0.050 * (prev.stability - 0.50)
        - 0.015 * prev.reflexivity
        - 0.040 * (p - 0.35).max(0.0)
        + noise(seed, year, "institutions");
    let mut r = prev.reflexivity
        + 0.006
        + 0.050 * (p - 0.35).max(0.0)
        + noise(seed, year, "reflexivity");
    if let Some(c) = shock {
        s += c.stability_drift;
        e += c.energy_drift;
        i += c.inst_drift;
        r += c.reflex_drift;
        if since_crisis == 0 {
            s += c.stability_jump;
            e += c.energy_jump;
            i += c.inst_jump;
        }
        // A collapsing world becomes more reflexive and harder to model.
        r += 0.012 * (p - 0.45).max(0.0);
    }
    let _ = year;
    State {
        stability: clamp01(s),
        energy: clamp01(e),
        institutions: clamp01(i),
        reflexivity: clamp01(r),
    }
}

/// Run a baseline and a crisis branch. Returns the number of f64 values written
/// (horizon * COLS), or 0 if the buffer is null/too small or parameters invalid.
pub fn simulate(seed: u64, crisis_id: u32, crisis_year: u32, horizon: u32, out: &mut [f64]) -> usize {
    if crisis_id >= CRISIS_COUNT || horizon == 0 || horizon > 4096 {
        return 0;
    }
    if out.len() < (horizon as usize) * COLS {
        return 0;
    }
    let init = State { stability: 0.78, energy: 0.72, institutions: 0.70, reflexivity: 0.12 };
    let c = crisis(crisis_id);
    let mut base = init;
    let mut alt = init;
    let mut n = 0usize;
    for y in 0..horizon {
        let year = y + 1;
        let since = if year >= crisis_year { year - crisis_year } else { u32::MAX };
        let shock = if year >= crisis_year { Some(c) } else { None };
        base = step(seed, year, &base, None, 0);
        alt = step(seed, year, &alt, shock, if since == u32::MAX { 0 } else { since });
        let pb = pressure(&base);
        let pa = pressure(&alt);
        let div = (base.stability - alt.stability).abs()
            + (base.energy - alt.energy).abs()
            + (base.institutions - alt.institutions).abs();
        let row = [
            year as f64,
            base.stability, base.energy, base.institutions, pb,
            alt.stability, alt.energy, alt.institutions, pa,
            div,
        ];
        out[n..n + COLS].copy_from_slice(&row);
        n += COLS;
    }
    n
}

#[no_mangle]
pub extern "C" fn nexus_wasm_version() -> u32 {
    VERSION
}

#[no_mangle]
pub extern "C" fn nexus_wasm_crisis_count() -> u32 {
    CRISIS_COUNT
}

/// Allocate `len` f64 slots owned by the caller (free with `nexus_wasm_free`).
#[no_mangle]
pub extern "C" fn nexus_wasm_alloc(len: u32) -> *mut f64 {
    let mut v: Vec<f64> = Vec::with_capacity(len as usize);
    let ptr = v.as_mut_ptr();
    std::mem::forget(v);
    ptr
}

#[no_mangle]
pub extern "C" fn nexus_wasm_free(ptr: *mut f64, len: u32) {
    if !ptr.is_null() {
        unsafe {
            drop(Vec::from_raw_parts(ptr, 0, len as usize));
        }
    }
}

#[no_mangle]
pub extern "C" fn nexus_wasm_simulate(
    seed: u64,
    crisis_id: u32,
    crisis_year: u32,
    horizon: u32,
    out: *mut f64,
    out_cap: u32,
) -> u32 {
    if out.is_null() {
        return 0;
    }
    let slice = unsafe { std::slice::from_raw_parts_mut(out, out_cap as usize) };
    simulate(seed, crisis_id, crisis_year, horizon, slice) as u32
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn simulation_is_deterministic_and_bounded() {
        let mut a = vec![0.0f64; 30 * COLS];
        let mut b = vec![0.0f64; 30 * COLS];
        let n = simulate(7, 0, 8, 30, &mut a);
        assert_eq!(n, 30 * COLS);
        assert_eq!(simulate(7, 0, 8, 30, &mut b), n);
        assert_eq!(a, b);
        for row in a.chunks_exact(COLS) {
            assert!(row[0] >= 1.0 && row[0] <= 30.0, "bad year: {}", row[0]);
            for &v in row[1..].iter() {
                assert!(v.is_finite(), "non-finite value");
                assert!((0.0..=1.5).contains(&v), "out of range: {}", v);
            }
        }
    }

    #[test]
    fn branches_coincide_before_crisis_and_diverge_after() {
        let horizon = 24u32;
        let crisis_year = 8u32;
        let mut out = vec![0.0f64; horizon as usize * COLS];
        assert_eq!(simulate(999, 0, crisis_year, horizon, &mut out), horizon as usize * COLS);
        let mut diverged = false;
        for row in out.chunks_exact(COLS) {
            let year = row[0] as u32;
            if year < crisis_year {
                assert_eq!(row[1], row[5], "baseline/crisis differ before crisis at {}", year);
            }
            if year > crisis_year + 2 && row[9] > 1e-6 {
                diverged = true;
            }
        }
        assert!(diverged, "crisis branch never diverged");
    }

    #[test]
    fn every_crisis_has_an_effect() {
        for id in 0..CRISIS_COUNT {
            let mut out = vec![0.0f64; 24 * COLS];
            assert_eq!(simulate(7, id, 6, 24, &mut out), 24 * COLS);
            let last = &out[(24 - 1) * COLS..];
            assert!(last[9] > 1e-4, "crisis {} had no effect: {}", id, last[9]);
        }
    }

    #[test]
    fn rejects_invalid_requests() {
        let mut out = vec![0.0f64; 10 * COLS];
        assert_eq!(simulate(7, 99, 6, 10, &mut out), 0);
        assert_eq!(simulate(7, 0, 6, 0, &mut out), 0);
        assert_eq!(simulate(7, 0, 6, 11, &mut out), 0);
    }
}
