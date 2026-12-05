import re
import sys

fn = sys.argv[1]
lines = open(fn, encoding="utf-8", errors="replace").readlines()
starts = [i for i, l in enumerate(lines) if l.startswith(" Percent |")]
starts.append(len(lines))
print("sections:", len(starts) - 1)
a, b = starts[0], starts[1]
print("section0:", lines[a].strip()[:90])
rows = []
for l in lines[a:b]:
    m = re.match(r'^\s*([0-9.]+)\s*:\s+([0-9a-f]+):\s+(.*)$', l.rstrip())
    if m:
        rows.append((float(m.group(1)), m.group(2), m.group(3)))
rows.sort(reverse=True)
print("total", round(sum(r[0] for r in rows), 1))
cum = 0
for pct, addr, ins in rows[:45]:
    cum += pct
    print("%6.2f%% %6.1f%% %s: %s" % (pct, cum, addr, ins[:66]))
