//! RNG determinista: SplitMix64 para tiradas + SHA 256 solo al derivar `fork(salt)`.
//! Del digest se conservan los primeros 64 bits, que son todo el estado de la rama: sirve para
//! simular, no es un generador criptográfico.
//! Réplica del contrato de `core/rng.py`; los vectores se validan en tests/differential.rs.

use crate::sha256::sha256;

const MASK64: u64 = u64::MAX;
const GAMMA: u64 = 0x9E3779B97F4A7C15;

fn seed_from_path(path: &[u8]) -> u64 {
    let d = sha256(path);
    let mut b = [0u8; 8];
    b.copy_from_slice(&d[..8]);
    u64::from_be_bytes(b)
}

#[derive(Clone, Debug)]
pub struct Rng {
    pub seed: u64,
    path: Vec<u8>,
    state: u64,
}

impl Rng {
    pub fn new(seed: u64) -> Self {
        let path = seed.to_string().into_bytes();
        let state = seed_from_path(&path);
        Self { seed, path, state }
    }

    fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(GAMMA) & MASK64;
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58476D1CE4E5B9) & MASK64;
        z = (z ^ (z >> 27)).wrapping_mul(0x94D049BB133111EB) & MASK64;
        z ^ (z >> 31)
    }

    pub fn next_f01(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 / (1u64 << 53) as f64
    }

    pub fn chance(&mut self, probability: f64) -> bool {
        self.next_f01() < probability
    }

    pub fn uniform(&mut self, low: f64, high: f64) -> f64 {
        low + (high - low) * self.next_f01()
    }

    pub fn randint(&mut self, low: u64, high: u64) -> u64 {
        if high < low { return low; }
        let span = high - low + 1;
        low + (self.next_u64() % span)
    }

    /// Rama independiente: SHA 256 sobre `path|fork:<salt>`. Mismo seed + misma cadena
    /// de forks produce siempre el mismo hijo, sin depender de `hash()` de CPython.
    pub fn fork(&self, salt: &str) -> Rng {
        let mut child_path = self.path.clone();
        child_path.extend_from_slice(b"|fork:");
        child_path.extend_from_slice(salt.as_bytes());
        let state = seed_from_path(&child_path);
        Rng { seed: self.seed, path: child_path, state }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn fork_is_deterministic_and_independent() {
        let r = Rng::new(999);
        let a = r.fork("repro:42:1000").next_f01();
        let b = r.fork("repro:42:1000").next_f01();
        let c = r.fork("repro:43:1000").next_f01();
        assert_eq!(a, b);
        assert_ne!(a, c);
    }
    #[test]
    fn draws_are_in_unit_interval() {
        let mut r = Rng::new(7);
        for _ in 0..1000 {
            let x = r.next_f01();
            assert!(x >= 0.0 && x < 1.0);
        }
    }
}
