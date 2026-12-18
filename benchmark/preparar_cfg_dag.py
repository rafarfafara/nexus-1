import io, re, sys, os
src, dst, out = sys.argv[1], sys.argv[2], sys.argv[3]
t = io.open(src, encoding="utf-8-sig").read()
t = re.sub(r'save_dir\s*=\s*"[^"]+"', 'save_dir = "%s"' % out.replace("\\", "/"), t)
with io.open(dst, "w", encoding="utf-8", newline="\n") as f:
    f.write(t)
print("config sin BOM:", dst, os.path.getsize(dst), "bytes")
