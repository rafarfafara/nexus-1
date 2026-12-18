"""Validador del Causal DAG v1. No modifica los eventos; solo reporta."""
import argparse, json, os, sys

FIELDS = ["event_id", "parent_event_ids", "equation", "weights", "rng_branch", "factors", "emerged"]


def check(events, mode):
    errors = []
    ids = set()
    by_id = {}
    for i, e in enumerate(events):
        eid = e.get("event_id") or ("legacy#%d" % i)
        if eid in ids:
            errors.append("event_id duplicado: %s" % eid)
        ids.add(eid)
        by_id[eid] = e
        if mode == "v2":
            for f in FIELDS:
                if f not in e:
                    errors.append("evento %d: falta campo %s" % (i, f))
            if e.get("equation") and not (e.get("weights") and e.get("factors")):
                errors.append("evento %d: equation sin weights/factors" % i)
            if e.get("emerged") and not e.get("rng_branch"):
                errors.append("evento %d: emerged=true sin rng_branch" % i)
            for p in e.get("parent_event_ids", []):
                if p not in ids and p not in by_id:
                    errors.append("evento %d: padre %s no resuelto" % (i, p))

    # padres futuros y aciclicidad (DFS con colores)
    color = {}
    future = 0
    def visit(eid, stack):
        color[eid] = 1
        e = by_id.get(eid, {})
        for p in e.get("parent_event_ids", []) or []:
            if p not in by_id:
                continue
            if by_id[p].get("year", 0) > e.get("year", 0):
                nonlocal_future[0] += 1
            if color.get(p) == 1:
                errors.append("ciclo detectado: %s -> %s" % (eid, p))
            elif color.get(p, 0) == 0:
                visit(p, stack + [eid])
        color[eid] = 2

    nonlocal_future = [0]
    for eid in list(by_id):
        if color.get(eid, 0) == 0:
            visit(eid, [])
    future = nonlocal_future[0]
    if future:
        errors.append("padres con year posterior: %d" % future)
    return {"eventos": len(events), "ids": len(ids), "futuros": future, "errores": errors[:20],
            "total_errores": len(errors)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--mode", choices=["legacy", "v2"], default="legacy")
    a = ap.parse_args()
    total = 0
    bad = 0
    for p in a.paths:
        if os.path.isdir(p):
            files = [os.path.join(p, f) for f in sorted(os.listdir(p)) if f.startswith("events_") and f.endswith(".json")]
        else:
            files = [p]
        for f in files:
            with open(f, encoding="utf-8") as fh:
                ev = json.load(fh)
            r = check(ev, a.mode)
            total += r["eventos"]
            bad += r["total_errores"]
            print("%s: %d eventos, %d errores" % (os.path.basename(f), r["eventos"], r["total_errores"]))
            for e in r["errores"][:3]:
                print("   -", e)
    print("TOTAL: %d eventos, %d errores (modo %s)" % (total, bad, a.mode))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
