import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
SRC = r"E:\precious_speed\BEST_20260913\DIV.CPP"
s = open(SRC, encoding="utf-8", errors="replace").read()
L = s.splitlines()
print("--- 分配/THP 相关行 ---")
for i, l in enumerate(L):
    if re.search(r"allocZeroed|madvise|\bmmap\b|new __m128d|new float64x2|new std::complex|new double|new char|new std::uint32|MADV_HUGEPAGE|ThreadStorage|std::vector<", l):
        t = l.strip()
        if t and not t.startswith("//"):
            print(f"{i+1:5d}: {t[:120]}")

# THP 运行时探针
s2 = s.replace("return 0;", """{ FILE* f=fopen("/proc/self/smaps_rollup","r"); if(f){char ln[256];
   while(fgets(ln,sizeof ln,f)) if(strstr(ln,"AnonHugePages")||strstr(ln,"Anonymous")||strstr(ln,"Rss")) fprintf(stderr,"PROBE %s",ln);
   fclose(f);} }
    return 0;""", 1) if s.count("return 0;") else s
open(r"E:\lc_boost\work\dd_probe.cpp", "w", encoding="utf-8").write(s2)
put(c, r"E:\lc_boost\work\dd_probe.cpp", f"{R}/src/dd_probe.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/dd_probe src/dd_probe.cpp 2>&1 | grep -E "error" | head -3; ls bin/dd_probe 2>/dev/null && ./bin/dd_probe < cases_dd/r_nearly_zero_01.in > /dev/null', timeout=1800)
print("--- THP 探针 (r_nearly_zero_01) ---")
print(o.strip()[-500:])
rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e page-faults -x, -- ./bin/dd_base < cases_dd/r_nearly_zero_01.in > /dev/null 2>/tmp/s.txt; grep page-faults /tmp/s.txt")
print(o.strip())
c.close()
