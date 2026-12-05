import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
rc,out,err = run(c, f"cd {R} && objdump -d --no-show-raw-insn bin/addhex_v3_g | sed -n '/<main>:/,/^$/p' | head -400", timeout=300)
open(r"E:\lc_boost\work\asm_v3.txt","w",encoding="utf-8").write(out)
print(len(out.splitlines()), "lines")
c.close()
