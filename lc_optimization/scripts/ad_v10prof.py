import re
import sys

sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'bin/v10' ; true", quiet=True)
cmd = ("cd " + R + " && rm -f /tmp/p10.data && "
       "taskset -c 0 perf record -e cycles:u -c 1200 -o /tmp/p10.data -- "
       "bash -c 'for i in $(seq 1 500); do ./bin/v10 < cases_ad/small_00.in > /dev/null; done' 2>/dev/null; "
       "perf annotate -i /tmp/p10.data --stdio --no-source > /tmp/p10.ann 2>/dev/null; "
       "nm -C -S bin/v10 | grep -E ' T main$'")
rc, o, e = run(c, cmd, timeout=2400, quiet=True)
print(o)
rc, ann, e2 = run(c, "cd " + R + " && cat /tmp/p10.ann", timeout=1200, quiet=True)
open(r"E:\lc_boost\work\v10_ann.txt", "w", encoding="utf-8", errors="replace").write(ann)
print("ann bytes", len(ann))
c.close()

m = re.search(r'([0-9a-f]{16})\s+([0-9a-f]{16})\s+T main', o)
start = int(m.group(1), 16)
size = int(m.group(2), 16)
end = start + size
print("main %x-%x" % (start, end))
lines = ann.splitlines()
starts = [i for i, l in enumerate(lines) if l.startswith(" Percent |")]
a, b = starts[0], starts[1]
rows = []
for l in lines[a:b]:
    mm = re.match(r'^\s*([0-9.]+)\s*:\s+([0-9a-f]+):\s+(.*)$', l.rstrip())
    if mm:
        ad = int(mm.group(2), 16)
        if start <= ad < end:
            rows.append((float(mm.group(1)), mm.group(2), mm.group(3).strip()))
print("rows", len(rows), "sum%", round(sum(r[0] for r in rows), 1))


def cls(ins):
    i = ins.split()[0]
    if "prefetch" in ins:
        return "scan-prefetch"
    if i in ("vpcmpeqb", "vpmovmskb", "vpmaxub"):
        return "scan-mask"
    if "tzcnt" in ins:
        return "scan-tzcnt"
    if i.startswith("j") or i in ("cmp", "test"):
        return "branch"
    if i in ("mulx", "mul", "imul", "shr", "shrx", "shl", "movabs"):
        return "fmt-div"
    if i == "lea":
        return "lea/ptr"
    if i in ("vmovdqu", "vmovd", "vmovdqa", "movdqu", "mov", "movzbl", "movslq"):
        return "load/store"
    return "other"


agg = {}
for pct, ad, ins in rows:
    k = cls(ins)
    agg[k] = agg.get(k, 0) + pct
for k, v in sorted(agg.items(), key=lambda kv: -kv[1]):
    print("  %-13s %6.2f%%" % (k, v))
rows.sort(reverse=True)
print("== top 12 ==")
for pct, ad, ins in rows[:12]:
    print("  %5.2f%%  %s  %-46s [%s]" % (pct, ad, ins[:46], cls(ins)))
