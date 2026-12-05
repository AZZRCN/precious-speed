import re
import sys

sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && cat /tmp/p.ann", timeout=1200, quiet=True)
open(r"E:\lc_boost\work\v9_ann.txt", "w", encoding="utf-8", errors="replace").write(o)
print("saved", len(o))
c.close()

lines = o.splitlines()
rows = []
for l in lines:
    m = re.match(r'^\s*([0-9.]+)\s*:\s+([0-9a-f]+):\s+(.*)$', l.rstrip())
    if m:
        rows.append((float(m.group(1)), m.group(2), m.group(3).strip()))
# keep only the main region: rows are already only from main (annotate splits by symbol);
# find the largest contiguous block
print("total rows", len(rows), "sum%", round(sum(r[0] for r in rows), 1))
rows.sort(reverse=True)


def classify(ins):
    i = ins.split()[0]
    if i in ("vpcmpeqb", "vpmovmskb", "vpmaxub", "vmovdqu", "vmovdqa", "prefetchnta"):
        if "prefetch" in ins:
            return "scan-prefetch"
        if i in ("vpcmpeqb", "vpmovmskb", "vpmaxub"):
            return "scan-mask"
        return "load/store"
    if "tzcnt" in ins:
        return "scan-tzcnt"
    if i.startswith("j") or i == "cmp" or i == "test":
        return "branch/cmp"
    if i in ("mulx", "mul", "imul", "shrx", "shr", "movabs"):
        return "format-div"
    if i in ("lea",):
        return "lea/ptr"
    return "other"


agg = {}
for pct, addr, ins in rows:
    k = classify(ins)
    agg[k] = agg.get(k, 0) + pct
print("== class totals ==")
for k, v in sorted(agg.items(), key=lambda kv: -kv[1]):
    print("  %-14s %6.2f%%" % (k, v))
print("== top 18 instructions ==")
cum = 0
for pct, addr, ins in rows[:18]:
    cum += pct
    print("  %5.2f%% cum=%5.1f%% %s: %-42s [%s]" % (pct, cum, addr, ins[:42], classify(ins)))
