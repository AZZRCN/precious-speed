import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
SRC = r"E:\precious_speed\BEST_20260913\MUL.CPP"
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
put(c, SRC, f"{R}/src/md_nohp.cpp")
put(c, SRC, f"{R}/src/md_leaf10.cpp")
put(c, SRC, f"{R}/src/md_leaf12.cpp")
run(c, f'cd {R} && {CXX} -DMUL_NO_HUGEPAGE -o bin/md_nohp src/md_nohp.cpp 2>&1 | grep error | head -3; '
        f'{CXX} -DMUL_FFT_LEAF_LOG=10 -o bin/md_leaf10 src/md_leaf10.cpp 2>&1 | grep error | head -3; '
        f'{CXX} -DMUL_FFT_LEAF_LOG=12 -o bin/md_leaf12 src/md_leaf12.cpp 2>&1 | grep error | head -3; '
        f'ls bin/md_nohp bin/md_leaf10 bin/md_leaf12', timeout=1200)

def meas(binary, case, reps=3):
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3; do taskset -c 0 perf stat -e cycles,instructions,page-faults -x, "
                      f"-- ./bin/{binary} < cases_md/{case}.in > /tmp/o.txt 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o + e).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit():
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    rc, o2, e2 = run(c, f"cd {R} && ./bin/{binary} < cases_md/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{case}.out && echo AC || echo BAD")
    return d, o2.strip()

print("=== large_small_00 A/B ===")
for b, lab in [("md_base", "THP 开(默认)"), ("md_nohp", "THP 关"), ("md_leaf10", "LEAF_LOG=10"), ("md_leaf12", "LEAF_LOG=12")]:
    d, st = meas(b, "large_small_00")
    print(f"  {lab:14s} cyc={d.get('cycles',0)/1e6:7.1f}M ins={d.get('instructions',0)/1e6:6.1f}M faults={d.get('page-faults',0):5d} {st}")
c.close()
