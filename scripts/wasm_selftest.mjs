// Node self-test for docs/assets/nexus_core.wasm (also used by tests/verificar_wasm.py).
// Usage: node scripts/wasm_selftest.mjs [path/to/nexus_core.wasm]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const wasmPath = process.argv[2] || path.join(here, '..', 'docs', 'assets', 'nexus_core.wasm');
const bytes = fs.readFileSync(wasmPath);
if (!(bytes[0] === 0x00 && bytes[1] === 0x61 && bytes[2] === 0x73 && bytes[3] === 0x6d)) {
  throw new Error('not a wasm binary');
}
const { instance } = await WebAssembly.instantiate(bytes, {});
const e = instance.exports;
const COLS = 10;
function run(seed, crisis, crisisYear, horizon) {
  const n = horizon * COLS;
  const ptr = e.nexus_wasm_alloc(n);
  if (!ptr) throw new Error('alloc failed');
  const written = e.nexus_wasm_simulate(BigInt(seed), crisis, crisisYear, horizon, ptr, n);
  const arr = new Float64Array(e.memory.buffer, ptr, n);
  const copy = Array.from(arr);
  e.nexus_wasm_free(ptr, n);
  return { written, copy };
}
const version = e.nexus_wasm_version();
const crises = e.nexus_wasm_crisis_count();
if (crises !== 6) throw new Error('unexpected crisis count ' + crises);
const report = { version: version.toString(16), crises, checks: [] };
for (let id = 0; id < crises; id++) {
  const a = run(7, id, 6, 24);
  const b = run(7, id, 6, 24);
  if (a.written !== 24 * COLS || JSON.stringify(a.copy) !== JSON.stringify(b.copy)) {
    throw new Error('non-deterministic crisis ' + id);
  }
  let diverged = false;
  for (let y = 0; y < 24; y++) {
    const row = a.copy.slice(y * COLS, (y + 1) * COLS);
    for (let i = 1; i < row.length; i++) { const v = row[i]; if (!Number.isFinite(v) || v < 0 || v > 1.5) throw new Error('out of range'); }
    if (row[0] < 6 && row[1] !== row[5]) throw new Error('pre-crisis divergence');
    if (row[0] > 8 && row[9] > 1e-6) diverged = true;
  }
  if (!diverged) throw new Error('crisis ' + id + ' did not diverge');
  const last = a.copy.slice(23 * COLS, 24 * COLS);
  report.checks.push({ id, divergence: Number(last[9].toFixed(6)), base_stability: Number(last[1].toFixed(4)), crisis_stability: Number(last[5].toFixed(4)) });
}
// invalid requests are rejected
const n = 10 * COLS;
const p = e.nexus_wasm_alloc(n);
if (e.nexus_wasm_simulate(7n, 99, 6, 10, p, n) !== 0) throw new Error('invalid crisis accepted');
if (e.nexus_wasm_simulate(7n, 0, 6, 10, 0, n) !== 0) throw new Error('null buffer accepted');
e.nexus_wasm_free(p, n);
report.bytes = bytes.length;
console.log('WASM SELFTEST: PASS ' + JSON.stringify(report));
