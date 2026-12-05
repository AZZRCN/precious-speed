import re
import sys

fn = sys.argv[1] if len(sys.argv) > 1 else r"E:\lc_boost\work\ann_v31_perf.txt"
lines = open(fn, encoding="utf-8", errors="replace").readlines()
# find sections
starts = [i for i, l in enumerate(lines) if l.startswith(" Percent |")]
starts.append(len(lines))
for si in range(len(starts) - 1):
    a, b = starts[si], starts[si + 1]
    name = lines[a].strip()[:80]
    if "Disassembly of" not in name:
        continue
    print("=" * 20, name)
    rows = []
    for l in lines[a:b]:
        m = re.match(r'^\s*([0-9.]+)\s*:\s+([0-9a-f]+):\s+(.*)$', l.rstrip())
        if m:
            rows.append((float(m.group(1)), m.group(2), m.group(3)))
    rows.sort(reverse=True)
    print("total pct", round(sum(r[0] for r in rows), 1))
    cum = 0
    for pct, addr, ins in rows[:60]:
        cum += pct
        print("%6.2f%% %6.1f%% %s: %s" % (pct, cum, addr, ins[:66]))
