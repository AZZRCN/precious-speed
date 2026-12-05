import re
import sys

fn = sys.argv[1]
topn = int(sys.argv[2]) if len(sys.argv) > 2 else 30
lines = open(fn, encoding="utf-8", errors="replace").readlines()
starts = [i for i, l in enumerate(lines) if l.startswith(" Percent |")]
starts.append(len(lines))
for si in range(min(len(starts) - 1, 6)):
    a, b = starts[si], starts[si + 1]
    name = lines[a].strip()
    if "Disassembly" not in name:
        continue
    rows = []
    for l in lines[a:b]:
        m = re.match(r'^\s*([0-9.]+)\s*:\s+([0-9a-f]+):\s+(.*)$', l.rstrip())
        if m:
            rows.append((float(m.group(1)), m.group(2), m.group(3)))
    rows.sort(reverse=True)
    print("=" * 20, name[:100])
    print("total %.1f" % sum(r[0] for r in rows))
    cum = 0
    for pct, addr, ins in rows[:topn]:
        cum += pct
        print("%6.2f%% %6.1f%% %s: %s" % (pct, cum, addr, ins[:70]))
