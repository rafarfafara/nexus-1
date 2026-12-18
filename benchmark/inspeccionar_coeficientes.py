import json, os, sys, collections
d = sys.argv[1]
f = os.path.join(d, "events_seed_7.json")
ev = json.load(open(f, encoding="utf-8"))
n = 0
keys = collections.Counter()
sample = []
for e in ev:
    data = e.get("data") or {}
    q = data.get("qsd")
    if isinstance(q, dict):
        n += 1
        keys.update(q.keys())
        if len(sample) < 2:
            sample.append(e)
print("eventos con qsd:", n, "de", len(ev))
print("claves qsd:", keys.most_common(15))
for e in sample:
    print("ejemplo:", json.dumps(e, ensure_ascii=False)[:1000])
