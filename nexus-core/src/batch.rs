//! Motor paralelo multi semilla (sin crates externos).
//! Cada semilla es independiente y determinista: mismo seed => mismo final_hash
//! sin importar cuántos hilos ni cómo se reparta el slice.

use std::thread;

use crate::meta;
use crate::power;
use crate::qsd;
use crate::rng::Rng;

pub type NexusRng = Rng;

#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct BatchSeedResult {
    pub seed: u64,
    pub final_hash: u64,
    pub max_p: f64,
    pub total_emerged: u32,
    pub total_draws: u64,
}

const FNV_OFFSET: u64 = 14695981039346656037;
const FNV_PRIME: u64 = 1099511628211;

fn fnv_bytes(h: &mut u64, bytes: &[u8]) {
    for b in bytes {
        *h ^= *b as u64;
        *h = h.wrapping_mul(FNV_PRIME);
    }
}

fn draw_f(rng: &mut NexusRng, draws: &mut u64) -> f64 {
    *draws += 1;
    rng.next_f01()
}

fn draw_int(rng: &mut NexusRng, draws: &mut u64, lo: u64, hi: u64) -> u64 {
    *draws += 1;
    rng.randint(lo, hi)
}

fn clamp(x: f64) -> f64 {
    x.max(0.0).min(1.0)
}

/// Trayectoria determinista de una semilla: QSD + Meta-QSD + power vector.
pub fn run_seed(seed: u64, steps_per_seed: u64) -> BatchSeedResult {
    let mut rng = NexusRng::new(seed);
    let mut draws: u64 = 0;
    let mut max_p: f64 = 0.0;
    let mut total_emerged: u32 = 0;
    let mut hash: u64 = FNV_OFFSET;
    fnv_bytes(&mut hash, &seed.to_le_bytes());

    let mut pol = [0.5f64; 5];
    let mut econ = [0.5f64; 5];
    let mut ia = [0.10f64, 0.80, 0.30, 0.20, 0.10];
    let mut graph = power::legacy_graph_bits();
    let mut rules = meta::default_rules();
    let mut meta_hash = meta::rules_hash(&rules).unwrap_or_default();
    fnv_bytes(&mut hash, meta_hash.as_bytes());

    for step in 0..steps_per_seed {
        // -- presión QSD (misma fórmula canónica, sin allocations en el hot loop) --
        let mut raw = [0.0f64; 8];
        let mut factors = [0.0f64; 8];
        for i in 0..8 {
            let u = draw_f(&mut rng, &mut draws);
            raw[i] = u;
            factors[i] = if i < 5 {
                clamp(0.4 * u + 0.35 * pol[i] + 0.25 * econ[i])
            } else if i < 7 {
                clamp(0.5 * u + 0.5 * ia[i - 5])
            } else {
                clamp(u)
            };
        }
        let composition = if step % 3 == 0 { "or" } else { "and" };
        let p = qsd::fast_p(0.8, &factors, composition, &[], 0.0);
        let emerged = p >= 0.5;
        if p > max_p {
            max_p = p;
        }
        if emerged {
            total_emerged = total_emerged.saturating_add(1);
        }

        // -- Meta-QSD: mutación de reglas cada 2048 pasos (índices deterministas) --
        if step % 2048 == 0 {
            let op = draw_int(&mut rng, &mut draws, 0, 3) as u32;
            let p0 = draw_int(&mut rng, &mut draws, 0, 9) as i32;
            let p1 = draw_int(&mut rng, &mut draws, 0, 200) as i32;
            let p2 = draw_int(&mut rng, &mut draws, 0, 100) as i32;
            let p3 = draw_int(&mut rng, &mut draws, 0, 1) as i32;
            if let Ok(new_rules) = meta::mutate_rules(&rules, op, p0, p1, p2, p3) {
                rules = new_rules;
                meta_hash = meta::rules_hash(&rules).unwrap_or_default();
                fnv_bytes(&mut hash, meta_hash.as_bytes());
            }
        }

        // -- power_vector: actualización continua y salto arquitectónico a veces --
        let idx = (step as usize) % 5;
        pol[idx] = clamp(0.94 * pol[idx] + 0.06 * p);
        econ[idx] = clamp(0.95 * econ[idx] + 0.05 * raw[4]);
        ia[idx] = clamp(0.95 * ia[idx] + 0.05 * raw[6]);
        if step % 64 == 0 && emerged {
            let conc = clamp(0.25 + 0.10 * raw[0]);
            let (np, ne, ni, ng) = power::architectural_leap(&pol, &econ, &ia, &graph, conc);
            pol = np;
            econ = ne;
            ia = ni;
            graph = ng;
        } else if step % 16 == 0 {
            let bit = ((step as usize) / 16) % (power::GRAPH_BYTES * 8);
            graph[bit / 8] ^= 1 << (bit % 8);
        }
        if step % 8192 == 0 {
            let ph = power::structural_hash(&pol, &econ, &ia, &graph);
            fnv_bytes(&mut hash, ph.as_bytes());
        }

        // -- trayectoria --
        fnv_bytes(&mut hash, &p.to_le_bytes());
        fnv_bytes(&mut hash, &[emerged as u8]);
        fnv_bytes(&mut hash, &pol[0].to_le_bytes());
        fnv_bytes(&mut hash, &econ[0].to_le_bytes());
        fnv_bytes(&mut hash, &ia[0].to_le_bytes());
    }

    BatchSeedResult {
        seed,
        final_hash: hash,
        max_p,
        total_emerged,
        total_draws: draws,
    }
}

/// Ejecuta todas las semillas secuencialmente (referencia y baseline de throughput).
pub fn run_sequential(seeds: &[u64], steps_per_seed: u64) -> Vec<BatchSeedResult> {
    seeds.iter().map(|s| run_seed(*s, steps_per_seed)).collect()
}

/// Motor paralelo con std::thread::scope. Divide las semillas en `num_cpus`
/// chunks lo más iguales posible; cada hilo corre sus semillas sin estado compartido.
pub fn run_batch(seeds: &[u64], steps_per_seed: u64) -> Vec<BatchSeedResult> {
    let n = seeds.len();
    if n == 0 {
        return Vec::new();
    }
    let num_cpus = thread::available_parallelism().map(|v| v.get()).unwrap_or(4).max(1);
    let n_threads = num_cpus.min(n);
    let chunk = (n + n_threads - 1) / n_threads;
    let mut out: Vec<BatchSeedResult> = vec![
        BatchSeedResult { seed: 0, final_hash: 0, max_p: 0.0, total_emerged: 0, total_draws: 0 };
        n
    ];
    thread::scope(|scope| {
        for (seed_chunk, out_chunk) in seeds.chunks(chunk).zip(out.chunks_mut(chunk)) {
            scope.spawn(move || {
                for (seed, slot) in seed_chunk.iter().zip(out_chunk.iter_mut()) {
                    *slot = run_seed(*seed, steps_per_seed);
                }
            });
        }
    });
    out
}
