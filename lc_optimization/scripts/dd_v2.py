import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
s = open(r"E:\precious_speed\BEST_20260913\DIV.CPP", encoding="utf-8", errors="replace").read()
n_tl = s.count("thread_local")
s = s.replace("thread_local ", "").replace("thread_local", "")
s = s.replace("#include <iostream>\n", "").replace("#include <iostream>", "")
print("removed thread_local:", n_tl, " iostream left:", s.count("<iostream>"))
open(r"E:\lc_boost\work\dd_v2.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\dd_v2.cpp", f"{R}/src/dd_v2.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/dd_v2 src/dd_v2.cpp 2>&1 | grep -E "error" | head -5; ls bin/dd_v2 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-200:])
if "BUILD_OK" in o:
    print("--- 依赖 ---")
    print(run(c, f"cd {R} && ldd bin/dd_v2 | wc -l; nm -u bin/dd_v2 | grep -cE 'GLIBCXX|CXXABI'; nm -u bin/dd_v2 | grep -E 'GLIBCXX|CXXABI'")[1][:700])
    names = run(c, f"cd {R}/cases_dd && for f in *.in; do echo ${{f%.in}}; done")[1].split()
    bad = []
    for nm in names:
        rc, o2, e2 = run(c, f"cd {R} && ./bin/dd_v2 < cases_dd/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_dd/{nm}.out && echo AC || echo BAD")
        if "BAD" in o2:
            bad.append(nm)
    print(f"AC {len(names)-len(bad)}/{len(names)} bad={bad}")
    def stat(b, cs):
        rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < cases_dd/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
        d = {}
        for line in (o2 + e2).splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit():
                d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
        return d
    for cs in ["r_nearly_zero_01", "burnikel_ziegler_bound_02", "medium_01"]:
        a = stat("dd_base", cs); b = stat("dd_v2", cs)
        print(f"  {cs:26s} cyc {a.get('cycles',0)/1e6:7.2f}M->{b.get('cycles',0)/1e6:7.2f}M "
              f"({(b.get('cycles',0)-a.get('cycles',0))/a.get('cycles',0)*100:+6.2f}%)")
c.close()
