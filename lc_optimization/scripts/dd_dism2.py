import sys, re, subprocess
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
code = r'''
import subprocess, re
out = subprocess.run(["objdump","-d","--no-show-raw-insn","/home/azzr/lc/bin/dd_base"],
                     capture_output=True, text=True).stdout.splitlines()
funcs = []
cur = None
for l in out:
    m = re.match(r"^([0-9a-f]+) <(.+)>:$", l)
    if m:
        cur = [m.group(1), m.group(2), []]
        funcs.append(cur)
    elif cur is not None:
        mm = re.match(r"^\s+([0-9a-f]+):\t(.*)$", l)
        if mm:
            cur[2].append((int(mm.group(1), 16), mm.group(2).strip()))
for addr, name, body in funcs:
    if "absSubMul1ILb1" not in name:
        continue
    # 找 backward jump = 循环
    labels = {}
    for a, ins in body:
        labels[a] = ins
    loop = None
    for a, ins in body:
        m = re.search(r"j\w+\s+([0-9a-f]+)", ins)
        if m:
            tgt = int(m.group(1), 16)
            if tgt < a:
                loop = (tgt, a)
    print(f"function {name[:50]}  static={len(body)}  loop={loop}")
    if loop:
        lo, hi = loop
        n = sum(1 for a, i in body if lo <= a <= hi)
        print(f"LOOP BODY: {n} instructions from {hex(lo)} to {hex(hi)}")
        for a, i in body:
            if lo <= a <= hi:
                print(f"  {a:x}: {i}")
'''
open(r"E:\lc_boost\work\dism2.py", "w", encoding="utf-8").write(code)
put(c, r"E:\lc_boost\work\dism2.py", f"{R}/dism2.py")
print(run(c, f"cd {R} && python3 dism2.py 2>&1 | head -140")[1][:6000])
c.close()
