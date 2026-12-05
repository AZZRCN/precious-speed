import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R = "/home/azzr/lc"
rc, out, err = run(c, f"cd {R} && objdump -d --no-show-raw-insn bin/addhex_v10 | sed -n '/<main>:/,/^$/p'", timeout=300)
lines = out.splitlines()
# find backward jumps to determine loop bodies
addrs = []
for ln in lines:
    m = re.match(r"\s+([0-9a-f]+):\s+(\S+)\s*(.*)", ln)
    if m:
        addrs.append((int(m.group(1), 16), m.group(2), m.group(3)))
# locate the tzcnt on newline loop head: find the biggest backward jump span
best = None
for i, (a, op, arg) in enumerate(addrs):
    if op.startswith("j") and arg.startswith(" ") is False:
        m = re.match(r"([0-9a-f]+) ", arg)
        if m:
            tgt = int(m.group(1), 16)
            if tgt < a and (a - tgt) > 200:
                span = (tgt, a)
                if best is None or (a - tgt) > (best[1] - best[0]):
                    best = span
print("loop span", best, "bytes")
cnt = sum(1 for a, op, arg in addrs if best[0] <= a <= best[1])
print("instructions in span:", cnt)
from collections import Counter
cc = Counter(op for a, op, arg in addrs if best[0] <= a <= best[1])
for k, v in cc.most_common(25):
    print(f"  {k:16s} {v}")
c.close()
