import json, sys, collections
p = sys.argv[1]
ev = json.load(open(p, encoding="utf-8"))
with_id = [e for e in ev if "event_id" in e]
with_qsd = [e for e in ev if isinstance(e.get("data", {}).get("qsd"), dict)]
with_reports = [e for e in ev if e.get("data", {}).get("qsd_reports")]
print("eventos:", len(ev), "con event_id:", len(with_id), "con qsd:", len(with_qsd), "con qsd_reports:", len(with_reports))
src = collections.Counter()
keys = collections.Counter()
for e in with_id:
    w = e.get("weights") or {}
    src[w.get("source", "?")] += 1
    for k in (e.get("factors") or {}):
        keys[k] += 1
print("sources:", dict(src))
print("factor keys:", keys.most_common(25))
for e in with_id[:5]:
    print("ejemplo:", e["type"], e["year"], list((e.get("factors") or {}).items())[:6], (e.get("weights") or {}).get("source"))
