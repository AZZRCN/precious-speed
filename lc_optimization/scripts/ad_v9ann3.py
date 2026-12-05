import re
import sys

sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && nm -C -S bin/v9 | grep -E ' T main$| t .*adEmit| T .*main'", timeout=600, quiet=True)
print(o)
c.close()
# parse nm for main
m = re.search(r'([0-9a-f]{16})\s+([0-9a-f]{16})\s+T main', o)
if not m:
    print("main not found in nm output")
    sys.exit(1)
main_start = int(m.group(1), 16)
main_size = int(m.group(2), 16)
main_end = main_start + main_size
print("main range %x-%x (%d bytes)" % (main_start, main_end, main_size))

lines = open(r"E:\lc_boost\work\v9_ann.txt", encoding="utf-8", errors="replace").readlines()
starts = [i for i, l in enumerate(lines) if l.startswith(" Percent |")]
a, b = starts[0], starts[1]
rows = []
for l in lines[a:b]:
    mm = re.match(r'^\s*([0-9.]+)\s*:\s+([0-9a-f]+):\s+(.*)$', l.rstrip())
    if mm:
        ad = int(mm.group(2), 16)
        if main_start <= ad < main_end:
            rows.append((float(mm.group(1)), mm.group(2), mm.group(3).strip()))
print("main rows", len(rows), "sum%", round(sum(r[0] for r in rows), 1))


def classify(ins):
    i = ins.split()[0]
    if "prefetch" in ins:
        return "scan-prefetch"
    if i in ("vpcmpeqb", "vpmovmskb", "vpmaxub", "vpcmpeqw"):
        return "scan-mask"
    if "tzcnt" in ins or "bsf" in ins:
        return "scan-tzcnt"
    if i.startswith("j") or i in ("cmp", "test"):
        return "branch/cmp"
    if i in ("mulx", "mul", "imul", "shrx", "shr", "shl", "movabs"):
        return "fmt-div"
    if i == "lea":
        return "lea/ptr"
    if i in ("vmovdqu", "vmovd", "vmovdqa", "movdqu", "movups", "mov", "movzbl", "movzwl", "movl"):
        return "load/store"
    return "other"


agg = {}
for pct, addr, ins in rows:
    k = classify(ins)
    agg[k] = agg.get(k, 0) + pct
print("== class totals (within main) ==")
for k, v in sorted(agg.items(), key=lambda kv: -kv[1]):
    print("  %-14s %6.2f%%" % (k, v))
rows.sort(reverse=True)
print("== top 22 ==")
cum = 0
for pct, addr, ins in rows[:22]:
    cum += pct
    print("  %5.2f%% cum=%5.1f%% %s  %-46s [%s]" % (pct, cum, addr, ins[:46], classify(ins)))
