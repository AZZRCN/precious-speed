import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
bins = sys.argv[1:]
c = connect()
raw = run(c, "cd %s && ls cases/*.in" % R, quiet=True)[1].split()
cases = [x.split("/")[-1][:-3] for x in raw]
allbest = {b: {} for b in bins}
for case in cases:
    for b in bins:
        best = {}
        for i in range(2):
            rc, o, e = run(c, "cd %s && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/%s < cases/%s.in > /dev/null" % (R, b, case), timeout=900, quiet=True)
            for l in e.splitlines():
                p = l.split(",")
                if len(p) >= 3 and p[0].isdigit():
                    best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
        allbest[b][case] = best
print("%-22s" % "case" + "".join("%16s" % b for b in bins))
tt = {b: 0 for b in bins}
for case in cases:
    row = "%-22s" % case
    for b in bins:
        m = allbest[b][case]
        tt[b] += m.get("cycles", 0)
        row += "%10.2fM/%4d" % (m.get("cycles", 0) / 1e6, m.get("page-faults", 0))
    print(row)
print("%-22s" % "TOTAL" + "".join("%10.2fM     " % (tt[b] / 1e6) for b in bins))
c.close()
