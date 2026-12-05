import re
import sys

fn = sys.argv[1]
tag = sys.argv[2]
lines = open(fn, encoding="utf-8", errors="replace").readlines()
starts = [i for i, l in enumerate(lines) if l.startswith(" Percent |")]
starts.append(len(lines))
for si in range(len(starts) - 1):
    a, b = starts[si], starts[si + 1]
    if tag not in lines[a]:
        continue
    rows = []
    for l in lines[a:b]:
        m = re.match(r'^\s*([0-9.]+)\s*:\s+([0-9a-f]+):\s+(.*)$', l.rstrip())
        if m:
            rows.append((float(m.group(1)), m.group(2), m.group(3)))
    rows.sort(reverse=True)
    print("=" * 10, tag, "total", round(sum(r[0] for r in rows), 1))
    cum = 0
    for pct, addr, ins in rows[:22]:
        cum += pct
        print("%6.2f%% %6.1f%% %s: %s" % (pct, cum, addr, ins[:70]))
