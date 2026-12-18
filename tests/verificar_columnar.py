"""Hito 9 (prototipo CSV, no Parquet): round-trip exacto sobre datos reales."""
import os, sys, json

REPO = r"C:\Users\29647\AppData\Local\Temp\opencode\nexus1\repo"
sys.path.insert(0, os.path.join(REPO, "nexus-causal"))
from nexus_causal import columnar as col

sources = [
    r"C:\Users\29647\AppData\Local\Temp\opencode\dag_v2\out_on\events.json",
    r"C:\Users\29647\OneDrive - Plan Sarmiento\Documentos\Proyecto predeterminado\NEXUS0_DOCUMENTACION\barrido_8m_v3_full\events_seed_7.json",
]
for p in sources:
    if not os.path.exists(p):
        print("FALTA:", p); continue
    events = json.load(open(p, encoding="utf-8"))
    ok = col.round_trip_ok(events)
    cols = col.to_columns(events)
    csv_path = os.path.join(REPO, "release", "columnar_%s.csv" % os.path.basename(p).replace(".json", ""))
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    col.write_csv(cols, csv_path)
    rebuilt = col.from_columns(col.read_csv(csv_path))
    ok_csv = [_j for _j in []]  # placeholder
    canon = lambda xs: [col._j(e) for e in xs]
    ok_csv = canon(events) == canon(rebuilt)
    size = os.path.getsize(csv_path)
    print("%s: %d eventos, round_trip_mem=%s, round_trip_csv=%s, csv=%d bytes" %
          (os.path.basename(p), len(events), ok, ok_csv, size))
    if not (ok and ok_csv):
        sys.exit(7)
print("COLUMNAR CSV VERIFICADO (NO ES PARQUET)")
