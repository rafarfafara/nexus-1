//! Bindings C ABI (base de los bindings Python por ctypes).
//! Alternativa a PyO3 mientras no hay linker MSVC: la API C es estable y se puede
//! enlazar después con PyO3 sin cambiar la firma del núcleo.

use std::ffi::CString;
use std::os::raw::{c_char, c_double, c_uint, c_void};

use crate::qsd::clamp;
use crate::rng::Rng;

#[no_mangle]
pub extern "C" fn nexus_version() -> *const c_char {
    // Puntero estático: seguro mientras el proceso viva.
    b"nexus-core 0.1.0\0".as_ptr() as *const c_char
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
