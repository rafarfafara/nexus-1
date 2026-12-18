import json, sys
p = sys.argv[1]
ev = json.load(open(p, encoding="utf-8"))
targets = ["civilization_collapsed", "mass_extinction", "war_declared", "government_changed", "tech_discovered", "kardashev_advanced"]
for t in targets:
    found = [e for e in ev if e.get("type") == t]
    if not found:
        print(t, "0 eventos")
        continue
    print("\n", t, len(found), "eventos")
    for e in found[:2]:
        print("  ", json.dumps(e, ensure_ascii=False)[:900])
