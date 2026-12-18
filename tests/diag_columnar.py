import os, sys, json
REPO = r"C:\Users\29647\AppData\Local\Temp\opencode\nexus1\repo"
sys.path.insert(0, os.path.join(REPO, "nexus-causal"))
from nexus_causal import columnar as col
p = r"C:\Users\29647\OneDrive - Plan Sarmiento\Documentos\Proyecto predeterminado\NEXUS0_DOCUMENTACION\barrido_8m_v3_full\events_seed_7.json"
events = json.load(open(p, encoding="utf-8"))
rebuilt = col.from_columns(col.to_columns(events))
for i, (a, b) in enumerate(zip(events, rebuilt)):
    ja, jb = col._j(a), col._j(b)
    if ja != jb:
        print("primer mismatch indice", i)
        print("orig:", ja[:600])
        print("rebuild:", jb[:600])
        for k in set(a) | set(b):
            if col._j(a.get(k)) != col._j(b.get(k)):
                print("campo:", k, "orig=", repr(a.get(k))[:200], "reb=", repr(b.get(k))[:200])
        break
