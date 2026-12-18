import os, io

ROOT = r"C:\Users\29647\Projects\nexus1"
OLD = r"C:\Users\29647\Projects\nexus1"
NEW = ROOT
OLDE = OLD.replace("\\", "\\\\")
NEWE = NEW.replace("\\", "\\\\")
SKIP = {".git", "target", "__pycache__"}

changed = []
for base, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP]
    for fn in files:
        if not fn.lower().endswith((".py", ".md", ".json", ".toml", ".txt")):
            continue
        p = os.path.join(base, fn)
        try:
            t = io.open(p, encoding="utf-8").read()
        except Exception:
            continue
        n = t.replace(OLDE, NEWE).replace(OLD, NEW)
        if n != t:
            with io.open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(n)
            changed.append(os.path.relpath(p, ROOT))

print("archivos actualizados:", len(changed))
for c in changed:
    print(" -", c)
