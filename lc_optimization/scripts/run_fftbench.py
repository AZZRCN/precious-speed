import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run, put

R = "/home/azzr/lc"
c = mh.connect()
put(c, r"E:\lc_boost\work\fftbench.cpp", f"{R}/src/fftbench.cpp")
cmd = (f"cd {R} && g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/fftbench src/fftbench.cpp "
       f"2>/dev/null; test -f bin/fftbench && echo OK || echo FAIL")
print(run(c, cmd, timeout=600)[1].strip())

EV = "cycles,instructions"
rows = {}
for mode in ["fill", "fwd", "inv", "pw", "pwsq"]:
    for n in [1 << 17, 1 << 18, 1 << 19, 1 << 20]:
        vals = {}
        for i in range(5):
            rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e {EV} -x, -- ./bin/fftbench {mode} {n} "
                              f"> /dev/null 2>/tmp/fb.txt; cat /tmp/fb.txt", timeout=600, quiet=True)
            for line in (o + e).splitlines():
                p = line.split(",")
                if len(p) >= 3 and p[0].isdigit():
                    vals[p[2]] = min(vals.get(p[2], 1 << 62), int(p[0]))
        rows[(mode, n)] = vals
        print(f"{mode:6s} n={n:>8d} cycles={vals.get('cycles',0):>11,d} ins={vals.get('instructions',0):>12,d}", flush=True)

print("\n=== 纯变换代价 (fwd/inv/pw 减去 fill) ===")
for mode in ["fwd", "inv", "pw", "pwsq"]:
    for n in [1 << 17, 1 << 18, 1 << 19, 1 << 20]:
        d = rows[(mode, n)]["cycles"] - rows[("fill", n)]["cycles"]
        print(f"{mode:6s} n={n:>8d} delta={d:>11,d}")
print("\n=== 关键比较: 2 x fwd(n) vs 1 x fwd(2n) ===")
for n in [1 << 17, 1 << 18, 1 << 19]:
    two = 2 * (rows[("fwd", n)]["cycles"] - rows[("fill", n)]["cycles"])
    one = rows[("fwd", 2 * n)]["cycles"] - rows[("fill", 2 * n)]["cycles"]
    print(f"n={n:>8d}  2*fwd(n)={two:>11,d}   1*fwd(2n)={one:>11,d}   ratio={one/two:.4f}")
c.close()
