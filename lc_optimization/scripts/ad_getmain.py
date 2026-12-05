import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && sed -n '/<main>:/,/^$/p' /tmp/d5.txt", timeout=900, quiet=True)
open(r"E:\lc_boost\work\main_v5.txt", "w", encoding="utf-8", errors="replace").write(o)
rc, o2, e2 = run(c, "cd " + R + " && sed -n '/<main>:/,/^$/p' /tmp/d6.txt", timeout=900, quiet=True)
open(r"E:\lc_boost\work\main_v6.txt", "w", encoding="utf-8", errors="replace").write(o2)
print(len(o.splitlines()), len(o2.splitlines()))
c.close()
