//! Bindings C ABI (base de los bindings Python por ctypes).
//! Alternativa a PyO3 mientras no hay linker MSVC: la API C es estable y se puede
//! enlazar después con PyO3 sin cambiar la firma del núcleo.

use std::ffi::CString;
use std::os::raw::{c_char, c_double, c_uint, c_void};

use crate::qsd::clamp;
use crate::rng::Rng;
use crate::batch::{self, BatchSeedResult};
use crate::dag;
use crate::{meta, power};
use std::slice;

#[no_mangle]
pub extern "C" fn nexus_version() -> *const c_char {
    // Puntero estático: seguro mientras el proceso viva.
    b"nexus1-core 1.0.0\0".as_ptr() as *const c_char
}

#[no_mangle]
pub extern "C" fn nexus_rng_new(seed: u64) -> *mut c_void {
    Box::into_raw(Box::new(Rng::new(seed))) as *mut c_void
}

#[no_mangle]
pub extern "C" fn nexus_rng_next_f01(ptr: *mut c_void) -> c_double {
    if ptr.is_null() { return 0.0; }
    unsafe { (*(ptr as *mut Rng)).next_f01() }
}

#[no_mangle]
pub extern "C" fn nexus_rng_fork(ptr: *mut c_void, salt: *const c_char) -> *mut c_void {
    if ptr.is_null() || salt.is_null() { return std::ptr::null_mut(); }
    let s = unsafe { std::ffi::CStr::from_ptr(salt) }.to_string_lossy();
    let child = unsafe { (*(ptr as *mut Rng)).fork(&s) };
    Box::into_raw(Box::new(child)) as *mut c_void
}

#[no_mangle]
pub extern "C" fn nexus_rng_free(ptr: *mut c_void) {
    if !ptr.is_null() {
        unsafe { drop(Box::from_raw(ptr as *mut Rng)); }
    }
}

#[no_mangle]
pub extern "C" fn nexus_qsd_and(a_emp: c_double, factors: *const c_double, n: c_uint) -> c_double {
    if factors.is_null() { return 0.0; }
    let slice = unsafe { std::slice::from_raw_parts(factors, n as usize) };
    let prod = slice.iter().fold(1.0, |acc, f| acc * clamp(*f));
    clamp(a_emp * prod)
}

/// Benchmark interno del núcleo: dibuja `n` uniformes y devuelve segundos transcurridos.
/// No sustituye al benchmark del motor completo; mide la primitiva RNG de Rust.
#[no_mangle]
pub extern "C" fn nexus_bench_rng(seed: u64, n: u64) -> c_double {
    let t0 = std::time::Instant::now();
    let mut r = Rng::new(seed);
    let mut acc = 0.0f64;
    for _ in 0..n {
        acc += r.next_f01();
    }
    let elapsed = t0.elapsed().as_secs_f64();
    // Evita que el optimizador elimine el bucle.
    std::hint::black_box(acc);
    elapsed
}

#[no_mangle]
pub extern "C" fn nexus_hello() -> *mut c_char {
    CString::new("nexus-core C ABI listo").unwrap().into_raw()
}

// 
// NEXUS 1 A/B: primitivas de poder y Meta QSD (C ABI, buffers del llamador).
// 

fn write_out(data: &[u8], out: *mut u8, cap: u32, out_len: *mut u32) -> i32 {
    if out.is_null() || out_len.is_null() { return -1; }
    unsafe { *out_len = data.len() as u32; }
    if cap < data.len() as u32 { return -2; }
    unsafe { std::ptr::copy_nonoverlapping(data.as_ptr(), out, data.len()); }
    0
}

unsafe fn read5(p: *const f64) -> [f64; 5] {
    let mut a = [0.0f64; 5];
    a.copy_from_slice(slice::from_raw_parts(p, 5));
    a
}

unsafe fn read_graph(p: *const u8) -> [u8; power::GRAPH_BYTES] {
    let mut g = [0u8; power::GRAPH_BYTES];
    g.copy_from_slice(slice::from_raw_parts(p, power::GRAPH_BYTES));
    g
}

#[no_mangle]
pub extern "C" fn nexus_power_structural_hash(
    pol: *const f64, econ: *const f64, ia: *const f64, graph: *const u8,
    out: *mut u8, cap: u32, out_len: *mut u32,
) -> i32 {
    if pol.is_null() || econ.is_null() || ia.is_null() || graph.is_null() { return -1; }
    let (p, e, i, g) = unsafe { (read5(pol), read5(econ), read5(ia), read_graph(graph)) };
    let h = power::structural_hash(&p, &e, &i, &g);
    write_out(h.as_bytes(), out, cap, out_len)
}

#[no_mangle]
pub extern "C" fn nexus_power_tlv_encode(
    pol: *const f64, econ: *const f64, ia: *const f64, graph: *const u8,
    out: *mut u8, cap: u32, out_len: *mut u32,
) -> i32 {
    if pol.is_null() || econ.is_null() || ia.is_null() || graph.is_null() { return -1; }
    let (p, e, i, g) = unsafe { (read5(pol), read5(econ), read5(ia), read_graph(graph)) };
    match power::encode_power_tlv(&p, &e, &i, &g) {
        Ok(bytes) => write_out(&bytes, out, cap, out_len),
        Err(_) => -3,
    }
}

#[no_mangle]
pub extern "C" fn nexus_power_tlv_decode(
    data: *const u8, len: u32, out_vecs: *mut f64, out_graph: *mut u8,
) -> i32 {
    if data.is_null() || out_vecs.is_null() || out_graph.is_null() { return -1; }
    let bytes = unsafe { slice::from_raw_parts(data, len as usize) };
    match power::decode_power_tlv(bytes) {
        Ok((p, e, i, g)) => {
            unsafe {
                let dst = slice::from_raw_parts_mut(out_vecs, 15);
                dst[0..5].copy_from_slice(&p);
                dst[5..10].copy_from_slice(&e);
                dst[10..15].copy_from_slice(&i);
                std::ptr::copy_nonoverlapping(g.as_ptr(), out_graph, power::GRAPH_BYTES);
            }
            0
        }
        Err(_) => -3,
    }
}

#[no_mangle]
pub extern "C" fn nexus_power_architectural_leap(
    pol: *const f64, econ: *const f64, ia: *const f64, graph: *const u8,
    concentracion: f64, out_vecs: *mut f64, out_graph: *mut u8,
) -> i32 {
    if pol.is_null() || econ.is_null() || ia.is_null() || graph.is_null()
        || out_vecs.is_null() || out_graph.is_null() { return -1; }
    let (p, e, i, g) = unsafe { (read5(pol), read5(econ), read5(ia), read_graph(graph)) };
    let (np, ne, ni, ng) = power::architectural_leap(&p, &e, &i, &g, concentracion);
    unsafe {
        let dst = slice::from_raw_parts_mut(out_vecs, 15);
        dst[0..5].copy_from_slice(&np);
        dst[5..10].copy_from_slice(&ne);
        dst[10..15].copy_from_slice(&ni);
        std::ptr::copy_nonoverlapping(ng.as_ptr(), out_graph, power::GRAPH_BYTES);
    }
    0
}

#[no_mangle]
pub extern "C" fn nexus_power_legacy_graph(out_graph: *mut u8) -> i32 {
    if out_graph.is_null() { return -1; }
    let g = power::legacy_graph_bits();
    unsafe { std::ptr::copy_nonoverlapping(g.as_ptr(), out_graph, power::GRAPH_BYTES); }
    0
}

#[no_mangle]
pub extern "C" fn nexus_metaqsd_default_tlv(
    out: *mut u8, cap: u32, out_len: *mut u32,
) -> i32 {
    match meta::encode_rules(&meta::default_rules()) {
        Ok(bytes) => write_out(&bytes, out, cap, out_len),
        Err(_) => -3,
    }
}

#[no_mangle]
pub extern "C" fn nexus_metaqsd_mutate(
    tlv_in: *const u8, in_len: u32, op: u32,
    p0: i32, p1: i32, p2: i32, p3: i32,
    out: *mut u8, cap: u32, out_len: *mut u32,
) -> i32 {
    if tlv_in.is_null() { return -1; }
    let bytes = unsafe { slice::from_raw_parts(tlv_in, in_len as usize) };
    let rules = match meta::decode_rules(bytes) { Ok(r) => r, Err(_) => return -3 };
    let new_rules = match meta::mutate_rules(&rules, op, p0, p1, p2, p3) {
        Ok(r) => r, Err(_) => return -4,
    };
    match meta::encode_rules(&new_rules) {
        Ok(b) => write_out(&b, out, cap, out_len),
        Err(_) => -3,
    }
}

#[no_mangle]
pub extern "C" fn nexus_metaqsd_evaluate(
    tlv_in: *const u8, in_len: u32, factors: *const f64, out_p: *mut f64,
) -> i32 {
    if tlv_in.is_null() || factors.is_null() || out_p.is_null() { return -1; }
    let bytes = unsafe { slice::from_raw_parts(tlv_in, in_len as usize) };
    let rules = match meta::decode_rules(bytes) { Ok(r) => r, Err(_) => return -3 };
    let mut fac = [0.5f64; 8];
    unsafe { fac.copy_from_slice(slice::from_raw_parts(factors, 8)); }
    let p = meta::evaluate(&rules, &fac);
    unsafe { *out_p = p; }
    0
}

#[no_mangle]
pub extern "C" fn nexus_metaqsd_equation(
    tlv_in: *const u8, in_len: u32, out: *mut u8, cap: u32, out_len: *mut u32,
) -> i32 {
    if tlv_in.is_null() { return -1; }
    let bytes = unsafe { slice::from_raw_parts(tlv_in, in_len as usize) };
    let rules = match meta::decode_rules(bytes) { Ok(r) => r, Err(_) => return -3 };
    let eq = meta::equation_string(&rules);
    write_out(eq.as_bytes(), out, cap, out_len)
}

#[no_mangle]
pub extern "C" fn nexus_metaqsd_rules_hash(
    tlv_in: *const u8, in_len: u32, out: *mut u8, cap: u32, out_len: *mut u32,
) -> i32 {
    if tlv_in.is_null() { return -1; }
    let bytes = unsafe { slice::from_raw_parts(tlv_in, in_len as usize) };
    let rules = match meta::decode_rules(bytes) { Ok(r) => r, Err(_) => return -3 };
    match meta::rules_hash(&rules) {
        Ok(h) => write_out(h.as_bytes(), out, cap, out_len),
        Err(_) => -3,
    }
}

// ---------------------------------------------------------------------------
// C: motor paralelo multi semilla (batch.rs)
// ---------------------------------------------------------------------------

#[no_mangle]
pub unsafe extern "C" fn nexus_batch_run(
    seeds_ptr: *const u64,
    n_seeds: usize,
    steps_per_seed: u64,
    out_ptr: *mut BatchSeedResult,
) -> i32 {
    if n_seeds == 0 {
        return 0;
    }
    if seeds_ptr.is_null() || out_ptr.is_null() {
        return -1;
    }
    let seeds = slice::from_raw_parts(seeds_ptr, n_seeds);
    let results = batch::run_batch(seeds, steps_per_seed);
    let out = slice::from_raw_parts_mut(out_ptr, n_seeds);
    out.copy_from_slice(&results);
    0
}

/// Versión secuencial explícita (referencia de paridad y baseline de throughput).
#[no_mangle]
pub unsafe extern "C" fn nexus_batch_run_sequential(
    seeds_ptr: *const u64,
    n_seeds: usize,
    steps_per_seed: u64,
    out_ptr: *mut BatchSeedResult,
) -> i32 {
    if n_seeds == 0 {
        return 0;
    }
    if seeds_ptr.is_null() || out_ptr.is_null() {
        return -1;
    }
    let seeds = slice::from_raw_parts(seeds_ptr, n_seeds);
    let results = batch::run_sequential(seeds, steps_per_seed);
    let out = slice::from_raw_parts_mut(out_ptr, n_seeds);
    out.copy_from_slice(&results);
    0
}

#[no_mangle]
pub extern "C" fn nexus_batch_result_size() -> u32 {
    std::mem::size_of::<BatchSeedResult>() as u32
}

// ---------------------------------------------------------------------------
// D: CausalDAG: validación topológica + anterioridad temporal + centralidad
// ---------------------------------------------------------------------------

unsafe fn dag_impl(
    event_ids: *const u64,
    years: *const i64,
    edges_from: *const usize,
    edges_to: *const usize,
    n_nodes: usize,
    n_edges: usize,
    out_outdegree: *mut f64,
    out_depth: *mut f64,
    out_centrality: *mut f64,
    out_error_node: *mut usize,
) -> i32 {
    if let Some(p) = out_error_node.as_mut() {
        *p = usize::MAX;
    }
    if n_nodes == 0 {
        return 0;
    }
    if event_ids.is_null() || years.is_null() || out_centrality.is_null() {
        return -3;
    }
    if n_edges > 0 && (edges_from.is_null() || edges_to.is_null()) {
        return -3;
    }
    let ids = slice::from_raw_parts(event_ids, n_nodes);
    let yrs = slice::from_raw_parts(years, n_nodes);
    let from: &[usize] = if n_edges == 0 { &[] } else { slice::from_raw_parts(edges_from, n_edges) };
    let to: &[usize] = if n_edges == 0 { &[] } else { slice::from_raw_parts(edges_to, n_edges) };
    match dag::analyze(ids, yrs, from, to, n_nodes) {
        Ok(res) => {
            unsafe {
                std::ptr::copy_nonoverlapping(res.centrality.as_ptr(), out_centrality, n_nodes);
                if !out_outdegree.is_null() {
                    std::ptr::copy_nonoverlapping(res.out_degree.as_ptr(), out_outdegree, n_nodes);
                }
                if !out_depth.is_null() {
                    std::ptr::copy_nonoverlapping(res.max_depth.as_ptr(), out_depth, n_nodes);
                }
            }
            0
        }
        Err((code, node)) => {
            if let Some(p) = out_error_node.as_mut() {
                *p = node;
            }
            code
        }
    }
}

#[no_mangle]
pub unsafe extern "C" fn nexus_dag_analyze(
    event_ids: *const u64,
    years: *const i64,
    edges_from: *const usize,
    edges_to: *const usize,
    n_nodes: usize,
    n_edges: usize,
    out_centrality: *mut f64,
    out_error_node: *mut usize,
) -> i32 {
    dag_impl(event_ids, years, edges_from, edges_to, n_nodes, n_edges,
             std::ptr::null_mut(), std::ptr::null_mut(), out_centrality, out_error_node)
}

#[no_mangle]
pub unsafe extern "C" fn nexus_dag_analyze_full(
    event_ids: *const u64,
    years: *const i64,
    edges_from: *const usize,
    edges_to: *const usize,
    n_nodes: usize,
    n_edges: usize,
    out_outdegree: *mut f64,
    out_depth: *mut f64,
    out_centrality: *mut f64,
    out_error_node: *mut usize,
) -> i32 {
    dag_impl(event_ids, years, edges_from, edges_to, n_nodes, n_edges,
             out_outdegree, out_depth, out_centrality, out_error_node)
}

#[no_mangle]
pub unsafe extern "C" fn nexus_dag_validate(
    event_ids: *const u64,
    years: *const i64,
    edges_from: *const usize,
    edges_to: *const usize,
    n_nodes: usize,
    n_edges: usize,
    out_centrality: *mut f64,
    out_error_node: *mut usize,
) -> i32 {
    nexus_dag_analyze(event_ids, years, edges_from, edges_to, n_nodes, n_edges,
                      out_centrality, out_error_node)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn abi_qsd_matches_expected() {
        let f = [0.9f64, 0.7, 1.0];
        assert!((nexus_qsd_and(0.8, f.as_ptr(), 3) - 0.504).abs() < 1e-12);
    }
    #[test]
    fn abi_rng_roundtrip() {
        let r = nexus_rng_new(999);
        let a = nexus_rng_next_f01(r);
        let b = nexus_rng_next_f01(r);
        assert!(a >= 0.0 && b >= 0.0);
        nexus_rng_free(r);
    }
}
