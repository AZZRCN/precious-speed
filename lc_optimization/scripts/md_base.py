import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
print("--- THP 状态 ---")
print(run(c, "cat /sys/kernel/mm/transparent_hugepage/enabled; cat /sys/kernel/mm/transparent_hugepage/defrag; "
            "grep -i huge /proc/meminfo | head -5; nproc")[1].strip())

SRC = r"E:\precious_speed\BEST_20260913\MUL.CPP"
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
put(c, SRC, f"{R}/src/md_base.cpp")
run(c, f"cd {R} && mkdir -p cases_md && ls cases_md | head -3")
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_base src/md_base.cpp 2>&1 | grep -E "error" | head -5; test -f bin/md_base && echo BUILD_OK', timeout=900)
print("build:", o.strip()[-60:])

CASES = ["large_small_00", "max_max_07", "fft_killer_00"]
print("--- 基线: cycles / instructions / page-faults (3 rep min) ---")
for case in CASES:
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3; do taskset -c 0 perf stat -e cycles,instructions,page-faults -x, "
                      f"-- ./bin/md_base < cases_md/{case}.in > /tmp/o.txt 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o + e).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit():
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    rc, o2, e2 = run(c, f"cd {R} && ./bin/md_base < cases_md/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{case}.out && echo AC || echo BAD")
    print(f"  {case:16s} cyc={d.get('cycles',0)/1e6:7.1f}M ins={d.get('instructions',0)/1e6:7.1f}M "
          f"faults={d.get('page-faults',0):5d}  {o2.strip()}")
c.close()
