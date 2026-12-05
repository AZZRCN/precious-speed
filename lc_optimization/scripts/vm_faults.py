import sys, os, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect(); R = "/home/azzr/lc"
EV = "cycles,instructions,page-faults,minor-faults"
for b in sys.argv[1:]:
    vals = {}
    for i in range(7):
        rc, out, err = run(c, f"cd {R} && taskset -c 0 perf stat -e {EV} -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=300)
        for line in err.splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit():
                vals[p[2]] = min(vals.get(p[2], 1 << 62), int(p[0]))
    print(f"{b:14s} cycles={vals.get('cycles',0):>12,d}  faults={vals.get('page-faults',0):>6,d}  minor={vals.get('minor-faults',0):>6,d}  ins={vals.get('instructions',0):>12,d}")
c.close()
