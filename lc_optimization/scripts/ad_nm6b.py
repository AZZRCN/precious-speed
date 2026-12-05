import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && nm -C bin/v6b | grep -E 'decParse|emitLong'; echo ---; objdump -d --no-show-raw-insn bin/v5final > /tmp/d5.txt; objdump -d --no-show-raw-insn bin/v6b > /tmp/d6.txt; echo ok", timeout=900, quiet=True)
print(o)
# extract the main loop instruction mnemonics for both, from the first tzcnt after main to the loop back-edge
import re
def loop(path):
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    ins = []
    inmain = False
    for l in lines:
        if "<main>:" in l:
            inmain = True
            continue
        if inmain and re.match(r'^[0-9a-f]+ <', l):
            break
        if inmain:
            m = re.match(r'^\s+[0-9a-f]+:\s+(\S+)', l)
            if m:
                ins.append(m.group(1))
    return ins
a = loop(r"E:\lc_boost\work\..\work\dummy") if False else None
c.close()
