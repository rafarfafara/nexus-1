//! Meta-QSD (B) — port Rust de `codigo/core/meta_qsd.py`.
//! Ley social como genoma TLV: términos {name, base, weight, op} + ancla/composición.
//! Operadores deterministas espejo de los de Python; la entropía la aporta el
//! llamador mediante índices/randints explícitos (el RNG sigue en core::rng).

use std::collections::BTreeMap;
use crate::sha256::sha256;
use crate::tlv;

pub const TAG_META: u8 = 250;
pub const MAX_TERMS: usize = 10;
pub const FACTOR_POOL: [&str; 8] = [
    "estabilidad", "legitimidad", "riesgo", "innovacion",
    "escasez", "entropia", "cohesion", "memoria",
];

#[derive(Clone, Debug, PartialEq)]
pub struct Term {
    pub name: String,
    pub base: String,
    pub weight: f64,
    pub op: String,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Rules {
    pub terms: Vec<Term>,
    pub a: f64,
    pub composition: String,
}

pub fn clamp(x: f64) -> f64 {
    x.max(0.0).min(1.0)
}

pub fn round6(x: f64) -> f64 {
    (x * 1e6).round() / 1e6
}

fn clamp_weight(x: f64) -> f64 {
    round6(x.max(0.05).min(2.0))
}

/// Formato float compatible con `json.dumps` de Python para nuestros valores.
fn fmt_py(v: f64) -> String {
    if (v.fract()).abs() < 1e-12 {
        format!("{:.1}", v)
    } else {
        format!("{}", v)
    }
}

pub fn default_rules() -> Rules {
    Rules {
        terms: vec![
            Term { name: "f_estabilidad".into(), base: "estabilidad".into(), weight: 0.8, op: "mul".into() },
            Term { name: "f_legitimidad".into(), base: "legitimidad".into(), weight: 0.7, op: "mul".into() },
            Term { name: "f_riesgo".into(), base: "riesgo".into(), weight: 0.4, op: "inhib".into() },
            Term { name: "f_innovacion".into(), base: "innovacion".into(), weight: 0.6, op: "mul".into() },
        ],
        a: 0.18,
        composition: "and".into(),
    }
}

fn term_json(t: &Term) -> Vec<u8> {
    // json.dumps(term, sort_keys=True, separators=(",", ":"))
    format!(
        "{{\"base\":\"{}\",\"name\":\"{}\",\"op\":\"{}\",\"weight\":{}}}",
        t.base, t.name, t.op, fmt_py(t.weight)
    ).into_bytes()
}

pub fn encode_rules(rules: &Rules) -> Result<Vec<u8>, String> {
    let mut blocks: BTreeMap<u8, Vec<u8>> = BTreeMap::new();
    for (i, t) in rules.terms.iter().take(MAX_TERMS).enumerate() {
        blocks.insert((i + 1) as u8, term_json(t));
    }
    let meta = format!(
        "{{\"a\":{},\"composition\":\"{}\"}}",
        fmt_py(rules.a), rules.composition
    ).into_bytes();
    blocks.insert(TAG_META, meta);
    tlv::encode(&blocks)
}

pub fn rules_hash(rules: &Rules) -> Result<String, String> {
    let bytes = encode_rules(rules)?;
    let d = sha256(&bytes);
    let mut hex = String::with_capacity(16);
    for b in d.iter().take(8) {
        hex.push_str(&format!("{:02x}", b));
    }
    Ok(hex)
}

fn extract_str(payload: &str, key: &str) -> Option<String> {
    let pat = format!("\"{}\":\"", key);
    let start = payload.find(&pat)? + pat.len();
    let rest = &payload[start..];
    let end = rest.find('"')?;
    Some(rest[..end].to_string())
}

fn extract_f64(payload: &str, key: &str) -> Option<f64> {
    let pat = format!("\"{}\":", key);
    let start = payload.find(&pat)? + pat.len();
    let rest = &payload[start..];
    let end = rest.find(|c| c == ',' || c == '}').unwrap_or(rest.len());
    rest[..end].trim().parse::<f64>().ok()
}

pub fn decode_rules(data: &[u8]) -> Result<Rules, String> {
    let blocks = tlv::decode(data)?;
    let mut terms: Vec<Term> = Vec::new();
    for (tag, raw) in blocks.iter() {
        if *tag == TAG_META {
            continue;
        }
        let s = String::from_utf8(raw.clone()).map_err(|_| "payload no UTF-8".to_string())?;
        let name = extract_str(&s, "name").ok_or_else(|| "término sin name".to_string())?;
        let base = extract_str(&s, "base").ok_or_else(|| "término sin base".to_string())?;
        let op = extract_str(&s, "op").ok_or_else(|| "término sin op".to_string())?;
        let weight = extract_f64(&s, "weight").ok_or_else(|| "término sin weight".to_string())?;
        terms.push(Term { name, base, weight, op });
    }
    if terms.is_empty() {
        return Ok(default_rules());
    }
    let mut a = 0.18;
    let mut composition = "and".to_string();
    if let Some(raw) = blocks.get(&TAG_META) {
        if let Ok(s) = String::from_utf8(raw.clone()) {
            if let Some(v) = extract_f64(&s, "a") { a = v; }
            if let Some(v) = extract_str(&s, "composition") { composition = v; }
        }
    }
    Ok(Rules { terms, a, composition })
}

pub fn equation_string(rules: &Rules) -> String {
    let mut parts: Vec<String> = Vec::new();
    for t in rules.terms.iter() {
        if t.op == "inhib" {
            parts.push(format!("(1-{:.3}*f_{})", t.weight, t.base));
        } else {
            parts.push(format!("{:.3}*f_{}", t.weight, t.base));
        }
    }
    let body = if parts.is_empty() { "1".to_string() } else { parts.join("*") };
    format!("p=clamp({:.3}*{},0,1)", rules.a, body)
}

pub fn factor_index(base: &str) -> Option<usize> {
    FACTOR_POOL.iter().position(|b| *b == base)
}

/// Evalúa la ley social con factores en el orden de FACTOR_POOL.
pub fn evaluate(rules: &Rules, factors: &[f64; 8]) -> f64 {
    let mut prod = 1.0f64;
    for t in rules.terms.iter() {
        let raw = match factor_index(&t.base) {
            Some(i) => clamp(factors[i]),
            None => 0.5,
        };
        let v = clamp(raw * t.weight);
        if t.op == "inhib" {
            prod *= 1.0 - v;
        } else {
            prod *= v;
        }
    }
    let p = clamp(rules.a * prod);
    (p * 1e10).round() / 1e10
}

pub fn evaluate_from_names(rules: &Rules, factors: &BTreeMap<String, f64>) -> f64 {
    let mut arr = [0.5f64; 8];
    for (i, name) in FACTOR_POOL.iter().enumerate() {
        if let Some(v) = factors.get(*name) {
            arr[i] = clamp(*v);
        }
    }
    evaluate(rules, &arr)
}

/// Mutación determinista con parámetros explícitos (espejo de `mutate_rules`).
/// op: 0=punto, 1=duplicacion, 2=delecion, 3=recombinacion.
/// - punto: p0=índice término, p1=randint(0,200)
/// - duplicacion: p0=índice término, p1=índice en free, p2=randint(0,100), p3=randint(0,1)
/// - delecion: p0=índice término
/// - recombinacion: p0=índice término, p1=randint(0,50)
pub fn mutate_rules(rules: &Rules, op: u32, p0: i32, p1: i32, p2: i32, p3: i32) -> Result<Rules, String> {
    let mut new = rules.clone();
    let n = new.terms.len();
    if n == 0 {
        return Err("reglas sin términos".to_string());
    }
    let idx = |raw: i32| -> usize {
        if raw < 0 { 0 } else { (raw as usize) % n }
    };
    match op {
        0 => {
            // punto
            let i = idx(p0);
            let delta = (p1 - 100) as f64 / 400.0;
            let before = new.terms[i].weight;
            new.terms[i].weight = clamp_weight(before + delta);
        }
        1 => {
            // duplicacion
            if n >= MAX_TERMS {
                let i = idx(p0);
                let w = new.terms[i].weight;
                new.terms[i].weight = clamp_weight(w * 1.1);
            } else {
                let i = idx(p0);
                let src = new.terms[i].clone();
                let used: Vec<String> = new.terms.iter().map(|t| t.base.clone()).collect();
                let free: Vec<&str> = FACTOR_POOL.iter().filter(|b| !used.iter().any(|u| u == *b)).map(|b| *b).collect();
                let base = if free.is_empty() {
                    src.base.clone()
                } else {
                    let k = if p1 < 0 { 0 } else { (p1 as usize) % free.len() };
                    free[k].to_string()
                };
                let mut num = 2usize;
                loop {
                    let candidate = format!("f_{}_{}", base, num);
                    if !new.terms.iter().any(|t| t.name == candidate) {
                        break;
                    }
                    num += 1;
                }
                let weight = clamp_weight(src.weight * (0.5 + p2 as f64 / 100.0));
                let op = if p3 == 0 { src.op.clone() } else { "mul".to_string() };
                new.terms.push(Term {
                    name: format!("f_{}_{}", base, num),
                    base,
                    weight,
                    op,
                });
            }
        }
        2 => {
            // delecion
            if n > 1 {
                let i = idx(p0);
                new.terms.remove(i);
            }
        }
        3 => {
            // recombinacion
            let i = idx(p0);
            let before_w = new.terms[i].weight;
            let before_op = new.terms[i].op.clone();
            let new_op = if before_op == "mul" { "inhib" } else { "mul" };
            new.terms[i].op = new_op.to_string();
            new.terms[i].weight = clamp_weight(1.0 - 0.5 * before_w + p1 as f64 / 100.0);
        }
        _ => return Err("operador desconocido".to_string()),
    }
    Ok(new)
}
