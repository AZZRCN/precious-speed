import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
run(c, f"cd {R} && rm -f bin/v6al; g++ {F} -falign-loops=32 -o bin/v6al src/v6.cpp 2>&1|head -3; ls bin/v6al", timeout=900)
best = {}
for i in range(7):
    rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,branch-misses -x, -- ./bin/v6al < cases_ad/small_00.in > /dev/null", timeout=900, quiet=True)
    for l in e.splitlines():
        p = l.split(",")
        if len(p) >= 3 and p[0].isdigit():
            best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
print("v6 -falign-loops=32: cyc=%.3fM ins=%.3fM brm=%d" % (best['cycles']/1e6, best['instructions']/1e6, best['branch-misses']))
c.close()
