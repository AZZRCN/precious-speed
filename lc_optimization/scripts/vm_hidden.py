import sys, os, re, statistics
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect(); R = "/home/azzr/lc"
EV = "cycles,instructions,page-faults,minor-faults,dTLB-load-misses,dTLB-store-misses,LLC-load-misses,LLC-store-misses"
for b in ["orig_addhex", "addhex_v11"]:
    vals = {}
    for i in range(5):
        rc, out, err = run(c, f"cd {R} && taskset -c 0 perf stat -e {EV} -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=300)
        for line in err.splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit():
                ev = p[2]
                v = int(p[0])
                vals[ev] = min(vals.get(ev, 1 << 62), v)
    print(f"== {b}")
    for k, v in vals.items():
        print(f"   {k:20s} {v:>14,d}")
    rc, out, err = run(c, f"cd {R} && strace -c -f ./bin/{b} < cases/small_00.in > /dev/null 2>/tmp/st; tail -12 /tmp/st", timeout=300)
    print(out)
c.close()
