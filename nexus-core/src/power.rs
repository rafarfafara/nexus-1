//! Primitivas y vectores de poder (A), port Rust de `codigo/core/power_vector.py`.
//! Tres dominios (política, economía, IA) × 5 f64 + grafo de roles 16×16 bits,
//! empaquetados en TLV, con hash estructural y salto arquitectónico.

use std::collections::BTreeMap;
use crate::sha256::sha256;
use crate::tlv;

pub const TAG_POLITICA: u8 = 10;
pub const TAG_ECONOMIA: u8 = 11;
pub const TAG_IA: u8 = 12;
pub const TAG_GRAPH: u8 = 13;

pub const ROLE_NODES: [&str; 16] = [
    "decision:humano",
    "decision:archivo",
    "decision:agente_autonomo",
    "decision:consenso",
    "ejecucion:humano",
    "ejecucion:autonomo",
    "memoria:humano",
    "memoria:archivo",
    "coercion:humano",
    "coercion:autonomo",
    "asignacion:humano",
    "asignacion:archivo",
    "asignacion:agente_autonomo",
    "objetivo:humano",
    "objetivo:agente",
    "supervision:humano",
];

pub const N_ROLES: usize = 16;
pub const GRAPH_BYTES: usize = (N_ROLES * N_ROLES + 7) / 8; // 32

pub const LEGACY_EDGES: [(usize, usize); 9] = [
    (0, 4), // decision:humano -> ejecucion:humano
    (0, 6), // decision:humano -> memoria:humano
    (6, 0), // memoria:humano -> decision:humano
    (0, 8), // decision:humano -> coercion:humano
    (0, 10), // decision:humano -> asignacion:humano
    (10, 13), // asignacion:humano -> objetivo:humano
    (13, 15), // objetivo:humano -> supervision:humano
    (15, 0), // supervision:humano -> decision:humano
    (0, 13), // decision:humano -> objetivo:humano
];

pub fn clamp(x: f64) -> f64 {
    x.max(0.0).min(1.0)
}

pub fn round6(x: f64) -> f64 {
    (x * 1e6).round() / 1e6
}

pub fn role_index(name: &str) -> Option<usize> {
    ROLE_NODES.iter().position(|n| *n == name)
}

pub fn graph_to_bytes(edges: &[(usize, usize)]) -> [u8; GRAPH_BYTES] {
    let mut bits = [0u8; GRAPH_BYTES];
    for (a, b) in edges.iter() {
        if *a < N_ROLES && *b < N_ROLES {
            let i = *a * N_ROLES + *b;
            bits[i / 8] |= 1 << (i % 8);
        }
    }
    bits
}

pub fn bytes_to_edges(bits: &[u8; GRAPH_BYTES]) -> Vec<(usize, usize)> {
    let mut out = Vec::new();
    for i in 0..(N_ROLES * N_ROLES) {
        if bits[i / 8] & (1 << (i % 8)) != 0 {
            out.push((i / N_ROLES, i % N_ROLES));
        }
    }
    out
}

pub fn legacy_graph_bits() -> [u8; GRAPH_BYTES] {
    graph_to_bytes(&LEGACY_EDGES)
}

fn round_half_even(x: f64) -> f64 {
    // Python round() usa redondeo al par más cercano; Rust round() redondea.5 lejos de cero.
    let f = x.floor();
    let d = x - f;
    if d == 0.5 {
        if (f as i64) % 2 == 0 { f } else { f + 1.0 }
    } else {
        x.round()
    }
}

fn qfmt(x: f64) -> String {
    let v = round_half_even(clamp(x) * 4.0) / 4.0;
    if (v.fract()).abs() < 1e-12 {
        format!("{:.1}", v)
    } else {
        format!("{}", v)
    }
}

/// Hash de la estructura: vector cuantizado a 0,25 + aristas ordenadas por nombre.
/// Reproduce exactamente el JSON de `power_vector.structural_hash` de Python.
pub fn structural_hash(pol: &[f64; 5], econ: &[f64; 5], ia: &[f64; 5], bits: &[u8; GRAPH_BYTES]) -> String {
    let mut edges: Vec<(&str, &str)> = bytes_to_edges(bits)
        .into_iter()
        .map(|(a, b)| (ROLE_NODES[a], ROLE_NODES[b]))
        .collect();
    edges.sort();
    let mut s = String::from("{\"e\":[");
    for (i, (a, b)) in edges.iter().enumerate() {
        if i > 0 { s.push(','); }
        s.push_str(&format!("[\"{}\",\"{}\"]", a, b));
    }
    s.push_str("],\"v\":{\"economia\":{");
    s.push_str(&format!("\"concentracion_asignacion\":{},\"costo_transaccion\":{},\"dependencia_algoritmica\":{},\"memoria_contable\":{},\"velocidad_ajuste\":{}",
        qfmt(econ[0]), qfmt(econ[2]), qfmt(econ[3]), qfmt(econ[4]), qfmt(econ[1])));
    s.push_str("},\"ia\":{");
    s.push_str(&format!("\"alineamiento\":{},\"autonomia\":{},\"capacidad_colectiva\":{},\"dependencia_memoria\":{},\"opacidad\":{}",
        qfmt(ia[1]), qfmt(ia[0]), qfmt(ia[4]), qfmt(ia[3]), qfmt(ia[2])));
    s.push_str("},\"politica\":{");
    s.push_str(&format!("\"concentracion_decision\":{},\"costo_coercion\":{},\"dependencia_algoritmica\":{},\"memoria_colectiva\":{},\"velocidad_respuesta\":{}",
        qfmt(pol[0]), qfmt(pol[2]), qfmt(pol[3]), qfmt(pol[4]), qfmt(pol[1])));
    s.push_str("}}}");
    let digest = sha256(s.as_bytes());
    let mut hex = String::with_capacity(16);
    for b in digest.iter().take(8) {
        hex.push_str(&format!("{:02x}", b));
    }
    hex
}

pub fn encode_power_tlv(
    pol: &[f64; 5],
    econ: &[f64; 5],
    ia: &[f64; 5],
    bits: &[u8; GRAPH_BYTES],
) -> Result<Vec<u8>, String> {
    let mut blocks: BTreeMap<u8, Vec<u8>> = BTreeMap::new();
    let pack = |vals: &[f64; 5]| -> Vec<u8> {
        let mut out = Vec::with_capacity(40);
        for v in vals.iter() {
            out.extend_from_slice(&v.to_le_bytes());
        }
        out
    };
    blocks.insert(TAG_POLITICA, pack(pol));
    blocks.insert(TAG_ECONOMIA, pack(econ));
    blocks.insert(TAG_IA, pack(ia));
    blocks.insert(TAG_GRAPH, bits.to_vec());
    tlv::encode(&blocks)
}

pub fn decode_power_tlv(data: &[u8]) -> Result<([f64; 5], [f64; 5], [f64; 5], [u8; GRAPH_BYTES]), String> {
    let blocks = tlv::decode(data)?;
    let unpack = |tag: u8| -> [f64; 5] {
        let mut out = [0.0f64; 5];
        if let Some(raw) = blocks.get(&tag) {
            if raw.len() == 40 {
                for i in 0..5 {
                    let mut b = [0u8; 8];
                    b.copy_from_slice(&raw[i * 8..i * 8 + 8]);
                    out[i] = round6(clamp(f64::from_le_bytes(b)));
                }
            }
        }
        out
    };
    let pol = unpack(TAG_POLITICA);
    let econ = unpack(TAG_ECONOMIA);
    let ia = unpack(TAG_IA);
    let mut bits = [0u8; GRAPH_BYTES];
    if let Some(raw) = blocks.get(&TAG_GRAPH) {
        let n = raw.len().min(GRAPH_BYTES);
        bits[..n].copy_from_slice(&raw[..n]);
    }
    Ok((pol, econ, ia, bits))
}

fn set_edge(bits: &mut [u8; GRAPH_BYTES], a: usize, b: usize) {
    let i = a * N_ROLES + b;
    bits[i / 8] |= 1 << (i % 8);
}

fn clear_edge(bits: &mut [u8; GRAPH_BYTES], a: usize, b: usize) {
    let i = a * N_ROLES + b;
    bits[i / 8] &= !(1 << (i % 8));
}

/// Salto arquitectónico: decisión distribuida archivo + agente autónomo + consenso.
/// Transición programada: lleva a una configuración fija e ignora `pol`, `econ` e `ia`
/// (igual que en Python). La simulación decide cuándo ocurre, no qué arquitectura resulta.
/// `concentracion` replica la pequeña variación aleatoria de Python; el hash
/// cuantizado sólo depende de que quede en el intervalo [0, 0.375).
pub fn architectural_leap(
    pol: &[f64; 5],
    econ: &[f64; 5],
    ia: &[f64; 5],
    bits: &[u8; GRAPH_BYTES],
    concentracion: f64,
) -> ([f64; 5], [f64; 5], [f64; 5], [u8; GRAPH_BYTES]) {
    let _ = (pol, econ, ia);
    let mut g = *bits;

    // decision:humano=0, ejecucion:humano=4, coercion:humano=8, asignacion:humano=10
    clear_edge(&mut g, 0, 4);
    clear_edge(&mut g, 0, 8);
    clear_edge(&mut g, 0, 10);
    // memoria:archivo=7, decision:archivo=1, decision:agente_autonomo=2,
    // decision:consenso=3, ejecucion:autonomo=5, asignacion:archivo=11,
    // asignacion:agente_autonomo=12, objetivo:agente=14, supervision:humano=15,
    // coercion:autonomo=9
    for (a, b) in [
        (7usize, 1usize), (1, 3), (2, 3), (3, 1), (3, 5), (3, 11),
        (3, 12), (11, 7), (14, 15), (7, 14), (3, 9),
    ] {
        set_edge(&mut g, a, b);
    }

    let p = [
        round6(clamp(concentracion)),
        0.85,
        0.20,
        0.90,
        0.95,
    ];
    let e = [0.35, 0.85, 0.20, 0.88, 0.92];
    let i = [0.80, 0.85, 0.15, 0.90, 0.88];
    (p, e, i, g)
}
