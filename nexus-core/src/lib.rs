//! nexus core, núcleo de referencia de NEXUS 1 en Rust.
//! Python sigue siendo el oráculo hasta que cada lote coincida byte a byte.
//! Licencia Apache 2.0.

pub mod batch;
pub mod dag;
pub mod events;
pub mod ffi;
pub mod meta;
pub mod power;
pub mod qsd;
pub mod rng;
pub mod sha256;
pub mod tlv;
pub mod wasm_demo;

pub use rng::Rng as NexusRng;

pub const YEAR_STEP: u64 = 100;

/// Un paso mínimo del motor: evalúa una presión y emite un evento si emerge.
/// El sorteo se hace con una rama hija, nunca con el RNG global.
pub fn step(
    rng: &rng::Rng,
    year: u64,
    factors: &std::collections::BTreeMap<String, f64>,
    salt: &str,
    bus: &mut events::EventBus,
) -> bool {
    let branch = rng.fork(salt);
    let mut child = branch.clone();
    let report = qsd::pressure(0.8, factors, "and", &[], 0.0, None, 1.0, "instant", 0.5);
    let emerged = report.emerged && child.next_f01() < report.p;
    let mut e = events::Event::new(year, "qsd_emergence", "presión qsd evaluada");
    e.emerged = emerged;
    e.equation = Some("p=clamp(a_emp*prod(f_i),0,1)".to_string());
    e.rng_branch = Some(salt.to_string());
    bus.emit(e);
    emerged
}
