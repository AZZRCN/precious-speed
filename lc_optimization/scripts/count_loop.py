import re
import sys

fn = sys.argv[1]
lo = int(sys.argv[2], 0)
hi = int(sys.argv[3], 0)
txt = open(fn, encoding="utf-8", errors="replace").read().splitlines()
n = 0
addrs = []
for l in txt:
    m = re.match(r'^\s+([0-9a-f]+):\s+(\S+.*)$', l)
    if m:
        a = int(m.group(1), 16)
        if lo <= a < hi:
            n += 1
            addrs.append((a, m.group(2)))
print("instructions in [%x,%x): %d" % (lo, hi, n))
for a, ins in addrs:
    print("%x: %s" % (a, ins[:70]))
