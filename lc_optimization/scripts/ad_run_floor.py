import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
put(c, r"E:\lc_boost\work\adddec_floor.cpp", f"{R}/src/floor.cpp")
run(c, "pkill -9 -f 'bin/floor' ; true", quiet=True)
print(run(c, f"cd {R} && rm -f bin/floor; g++ {F} -o bin/floor src/floor.cpp 2>&1|head -3; ls bin/floor", timeout=900)[1])


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


# floor: stride scan and full scan
for mode, arg in [("stride64", ""), ("full", "x")]:
    best = {}
    for i in range(7):
        o = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/floor < cases_ad/small_00.in {arg} > /dev/null")
        for l in o.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print("floor %-9s cyc=%7.3fM ins=%7.3fM flt=%d" % (mode, best.get('cycles', 0)/1e6,
          best.get('instructions', 0)/1e6, best.get('page-faults', 0)))
# startup (T=0)
for b in ["floor", "v10"]:
    best = {}
    for i in range(7):
        o = sh(f"cd {R} && printf '0\\n' | taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/{b} > /dev/null")
        for l in o.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print("startup %-6s cyc=%7.3fM ins=%7.3fM flt=%d" % (b, best.get('cycles', 0)/1e6,
          best.get('instructions', 0)/1e6, best.get('page-faults', 0)))
c.close()
