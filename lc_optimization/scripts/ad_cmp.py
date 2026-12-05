"""Interleaved A/B for ADD_DEC: N rounds, min cycles; case selectable."""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
N = int(sys.argv[1])
bins = sys.argv[2:]
case = "small_00"
if bins and bins[0].startswith("case="):
    case = bins[0][5:]
    bins = bins[1:]
c = connect()
run(c, "pkill -9 -f 'bin/adv' ; pkill -9 -f 'bin/adddec' ; true", quiet=True)
best = {b: {} for b in bins}
for r in range(N):
    for b in bins:
        rc, o, e = run(c, "cd %s && taskset -c 0 perf stat -e cycles,instructions,page-faults,branch-misses,L1-dcache-load-misses -x, -- ./bin/%s < cases_ad/%s.in > /dev/null" % (R, b, case),
                       timeout=900, quiet=True)
        for l in e.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[b][p[2]] = min(best[b].get(p[2], 1 << 62), int(p[0]))
for b in bins:
    m = best[b]
    print(f"{b:10s} cyc={m.get('cycles',0)/1e6:7.3f}M ins={m.get('instructions',0)/1e6:7.3f}M "
          f"flt={m.get('page-faults',0)} brm={m.get('branch-misses',0)} l1m={m.get('L1-dcache-load-misses',0)}")
c.close()
