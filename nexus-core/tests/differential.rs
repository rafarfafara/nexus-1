//! Test diferencial: el núcleo Rust debe reproducir los vectores generados por el oráculo Python.
//! Si esto falla, el port no puede declararse listo (compuerta del hito 7).

use nexus_core::qsd::{from_pairs, pressure};
use nexus_core::rng::Rng;

mod vectors {
    include!("vectors.rs");
}

#[test]
fn rng_draws_match_python_oracle() {
    let mut r = Rng::new(vectors::SEED);
    for (i, expected) in vectors::DRAWS.iter().enumerate() {
        let got = r.next_f01();
        assert!((got - expected).abs() < 1e-15, "draw {}: {} != {}", i, got, expected);
    }
}

#[test]
fn fork_draws_match_python_oracle() {
    let parent = Rng::new(vectors::SEED);
    let mut child = parent.fork(vectors::FORK_SALT);
    for (i, expected) in vectors::FORK_DRAWS.iter().enumerate() {
        let got = child.next_f01();
        assert!((got - expected).abs() < 1e-15, "fork draw {}: {} != {}", i, got, expected);
    }
}

#[test]
fn qsd_pressures_match_python_oracle() {
    let and = pressure(0.8, &from_pairs(&[("a", 0.9), ("b", 0.7), ("c", 1.0)]),
                       "and", &[], 0.0, None, 1.0, "instant", 0.5);
    assert!((and.p - vectors::Q_AND).abs() < 1e-12, "and: {} != {}", and.p, vectors::Q_AND);

    let or = pressure(0.8, &from_pairs(&[("a", 0.2), ("b", 0.3)]),
                      "or", &[], 0.0, None, 1.0, "instant", 0.5);
    assert!((or.p - vectors::Q_OR).abs() < 1e-12, "or: {} != {}", or.p, vectors::Q_OR);

    let inh = pressure(0.8, &from_pairs(&[("a", 0.9), ("b", 0.6)]),
                       "and", &["b"], 0.0, None, 1.0, "instant", 0.5);
    assert!((inh.p - vectors::Q_INH).abs() < 1e-12, "inh: {} != {}", inh.p, vectors::Q_INH);
}
