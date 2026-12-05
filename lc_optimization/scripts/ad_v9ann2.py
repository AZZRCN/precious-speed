import re
import sys

lines = open(r"E:\lc_boost\work\v9_ann.txt", encoding="utf-8", errors="replace").readlines()
starts = [i for i, l in enumerate(lines) if l.startswith(" Percent |")]
starts.append(len(lines))
best = None
for si in range(len(starts) - 1):
    a, b = starts[si], starts[si + 1]
    hdr = lines[a]
    if "main>" in hdr:
        best = (a, b, hdr.strip())
if not best:
    print("main section not found; headers:")
    for si in range(len(starts) - 1):
        print(lines[starts[si]].strip()[:120])
    sys.exit(1)
a, b, hdr = best
print("SECTION:", hdr[:140])
rows = []
for l in lines[a:b]:
    m = re.match(r'^\s*([0-9.]+)\s*:\s+([0-9a-f]+):\s+(.*)$', l.rstrip())
    if m:
        rows.append((float(m.group(1)), m.group(2), m.group(3).strip()))
print("rows", len(rows), "sum%", round(sum(r[0] for r in rows), 1))


def classify(ins):
    i = ins.split()[0]
    if "prefetch" in ins:
        return "scan-prefetch"
    if i in ("vpcmpeqb", "vpmovmskb", "vpmaxub"):
        return "scan-mask"
    if "tzcnt" in ins:
        return "scan-tzcnt"
    if i in ("vmovdqu", "vmovd", "vmovdqa", "movdqu", "movups", "mov"):
        return "load/store"
    if i in ("mulx", "mul", "imul", "shrx", "shr", "movabs", "imulq"):
        return "fmt-div"
    if i == "lea":
        return "lea/ptr"
    if i.startswith("j") or i in ("cmp", "test"):
        return "branch/cmp"
    return "other"


agg = {}
for pct, addr, ins in rows:
    k = classify(ins)
    agg[k] = agg.get(k, 0) + pct
print("== class totals ==")
for k, v in sorted(agg.items(), key=lambda kv: -kv[1]):
    print("  %-14s %6.2f%%" % (k, v))
rows.sort(reverse=True)
print("== top 20 ==")
cum = 0
for pct, addr, ins in rows[:20]:
    cum += pct
    print("  %5.2f%% cum=%5.1f%% %s  %-44s [%s]" % (pct, cum, addr, ins[:44], classify(ins)))
