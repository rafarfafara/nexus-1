//! Presión qsd canónica: p = clamp(a_emp * prod(f_i), 0, 1).
//! El sorteo NO se hace aquí: se ejecuta afuera con rng.fork(salt). Reporte auditable.

use std::collections::BTreeMap;

pub fn clamp(x: f64) -> f64 { x.max(0.0).min(1.0) }

fn compose_and(factors: &[f64]) -> f64 {
    factors.iter().fold(1.0, |acc, f| acc * clamp(*f))
}

fn compose_or(factors: &[f64]) -> f64 {
    1.0 - factors.iter().fold(1.0, |acc, f| acc * (1.0 - clamp(*f)))
}

#[derive(Clone, Debug)]
pub struct QsdState {
    pub prev: BTreeMap<String, f64>,
    pub integral: BTreeMap<String, f64>,
}

impl Default for QsdState {
    fn default() -> Self { Self { prev: BTreeMap::new(), integral: BTreeMap::new() } }
}

#[derive(Clone, Debug, PartialEq)]
pub struct Report {
    pub a: f64,
    pub p: f64,
    pub factors: BTreeMap<String, f64>,
    pub composition: String,
    pub inhibition: Vec<String>,
    pub saturation: f64,
    pub mode: String,
    pub emerged: bool,
}

#[allow(clippy::too_many_arguments)]
pub fn pressure(
    a_emp: f64,
    factors: &BTreeMap<String, f64>,
    composition: &str,
    inhibition: &[&str],
    saturation: f64,
    state: Option<&mut QsdState>,
    dt: f64,
    mode: &str,
    alpha: f64,
) -> Report {
    let mut st = state;
    let mut effective = BTreeMap::new();
    for (name, raw) in factors.iter() {
        let mut v = clamp(*raw);
        if let Some(s) = st.as_deref_mut() {
            match mode {
                "history" => {
                    let prev = *s.prev.get(name).unwrap_or(&v);
                    v = clamp(alpha * prev + (1.0 - alpha) * v);
                }
                "accum" => {
                    let acc = s.integral.get(name).copied().unwrap_or(0.0) + v * dt;
                    s.integral.insert(name.clone(), acc);
                    v = clamp(acc);
                }
                "trigger" => {
                    let prev = *s.prev.get(name).unwrap_or(&v);
                    v = clamp((v - prev).abs());
                }
                _ => {}
            }
            s.prev.insert(name.clone(), clamp(*raw));
        }
        effective.insert(name.clone(), v);
    }

    let vals: Vec<f64> = effective.iter()
        .filter(|(k, _)| !inhibition.contains(&k.as_str()))
        .map(|(_, v)| *v)
        .collect();
    let mut prod = match composition {
        "or" => compose_or(&vals),
        _ => compose_and(&vals),
    };
    for k in inhibition {
        if let Some(v) = effective.get(*k) {
            prod *= 1.0 - clamp(*v);
        }
    }
    prod = clamp(prod);
    let p = (a_emp.max(0.0) * prod + saturation.max(0.0)).min(1.0);
    let p = (p * 1e10).round() / 1e10;

    Report {
        a: a_emp,
        p,
        factors: effective.iter().map(|(k, v)| (k.clone(), (v * 1e10).round() / 1e10)).collect(),
        composition: composition.to_string(),
        inhibition: inhibition.iter().map(|s| s.to_string()).collect(),
        saturation,
        mode: mode.to_string(),
        emerged: p >= 0.5,
    }
}

pub fn from_pairs(pairs: &[(&str, f64)]) -> BTreeMap<String, f64> {
    pairs.iter().map(|(k, v)| (k.to_string(), *v)).collect()
}

/// Versión sin allocaciones de la presión qsd canónica para el motor paralelo.
/// Misma fórmula: p = clamp(a_emp * composición(f_i), 0, 1), redondeada a 1e-10.
pub fn fast_p(a_emp: f64, factors: &[f64], composition: &str, inhibition: &[usize], saturation: f64) -> f64 {
    let mut prod = 1.0f64;
    for (i, raw) in factors.iter().enumerate() {
        let v = clamp(*raw);
        if inhibition.contains(&i) {
            continue;
        }
        if composition == "or" {
            prod *= 1.0 - v;
        } else {
            prod *= v;
        }
    }
    if composition == "or" {
        prod = 1.0 - prod;
    }
    for idx in inhibition {
        if let Some(v) = factors.get(*idx) {
            prod *= 1.0 - clamp(*v);
        }
    }
    let prod = clamp(prod);
    let p = (a_emp.max(0.0) * prod + saturation.max(0.0)).min(1.0);
    (p * 1e10).round() / 1e10
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn canonical_and() {
        let f = from_pairs(&[("a", 0.9), ("b", 0.7), ("c", 1.0)]);
        assert_eq!(pressure(0.8, &f, "and", &[], 0.0, None, 1.0, "instant", 0.5).p, 0.504);
    }
    #[test]
    fn inhibition_reduces() {
        let f = from_pairs(&[("a", 0.9), ("b", 0.6)]);
        let r = pressure(0.8, &f, "and", &["b"], 0.0, None, 1.0, "instant", 0.5);
        assert_eq!(r.p, 0.288);
        assert!(!r.emerged);
    }
}
