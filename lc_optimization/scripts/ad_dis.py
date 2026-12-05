import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, f"cd {R} && objdump -d --no-show-raw-insn bin/pf1024", timeout=600, quiet=True)
open(r"E:\lc_boost\work\dis_adv2.txt", "w", encoding="utf-8", errors="replace").write(o)
print(len(o.splitlines()))
c.close()
