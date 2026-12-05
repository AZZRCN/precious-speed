import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


run(c, "pkill -9 -f 'lc/bin/' ; true", quiet=True)
print(sh(f"cd {R} && head -c 40 cases_ad/small_00.in; echo; wc -l cases_ad/small_00.in; ls -la cases_ad/small_00.in cases_ad/small_00.out"))
print(sh(f"cd {R} && head -2 cases_ad/small_00.in; head -c 30 cases_ad/small_00.out; echo"))

# 不同编译 flag 的 baseline
variants = {
    "ad_znver3": "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3",
    "ad_nomarch": "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE",
    "ad_native": "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=native",
    "ad_cpp23": "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3",
}
for name, F in variants.items():
    o = sh(f"cd {R} && g++ {F} -o bin/{name} src/adddec_v1.cpp 2>&1|head -3; ls bin/{name} 2>/dev/null || echo NOBIN", timeout=1800)
    if "NOBIN" in o:
        print(name, "BUILD FAIL")
        continue
    best = {}
    for i in range(5):
        o2 = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults,branch-misses -x, -- ./bin/{name} < cases_ad/small_00.in > /dev/null")
        for l in o2.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print("%-12s %-60s cyc=%.3fM ins=%.3fM flt=%d brm=%d" % (name, F, best.get('cycles', 0) / 1e6, best.get('instructions', 0) / 1e6, best.get('page-faults', 0), best.get('branch-misses', 0)))
c.close()
