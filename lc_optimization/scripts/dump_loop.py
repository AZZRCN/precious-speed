import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
rc, o, e = run(c, "cd /home/azzr/lc && objdump -d --no-show-raw-insn bin/v32b", timeout=600, quiet=True)
open(r"E:\lc_boost\work\dis_v32b.txt", "w", encoding="utf-8", errors="replace").write(o)
print(len(o.splitlines()))
c.close()
