import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'bin/v10' ; true", quiet=True)
cmd = ("cd " + R + " && rm -f /tmp/pm.data && "
       "taskset -c 0 perf record -e cycles:u -c 2000 -o /tmp/pm.data -- "
       "bash -c 'for i in $(seq 1 120); do ./bin/v10 < cases_ad/max_max_03.in > /dev/null; done' 2>/dev/null; "
       "perf report -i /tmp/pm.data --stdio --sort=symbol 2>/dev/null | head -25")
rc, o, e = run(c, cmd, timeout=2400, quiet=True)
print(o)
# also the cycle count and I/O floor for this case
best = {}
for i in range(3):
    rc, o2, e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/v10 < cases_ad/max_max_03.in > /dev/null", timeout=900, quiet=True)
    for l in e2.splitlines():
        p = l.split(",")
        if len(p) >= 3 and p[0].isdigit():
            best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
print("max_max_03 cyc=%.3fM ins=%.3fM" % (best.get('cycles',0)/1e6, best.get('instructions',0)/1e6))
c.close()
