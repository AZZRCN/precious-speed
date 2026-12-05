import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
SRC = r"E:\precious_speed\BEST_20260913\MUL.CPP"
s = open(SRC, encoding="utf-8", errors="replace").read()
# 在 main 末尾打印 smaps_rollup 的 AnonHugePages / 总 anon
probe = r'''
    {   // PROBE: 运行时 THP 覆盖情况
        FILE* f = fopen("/proc/self/smaps_rollup", "r");
        if (f) { char line[256];
            while (fgets(line, sizeof line, f))
                if (strstr(line, "AnonHugePages") || strstr(line, "Rss") || strstr(line, "Anonymous"))
                    fprintf(stderr, "PROBE %s", line);
            fclose(f); }
    }
'''
i = s.rstrip().rfind("return 0;")
assert i > 0
s2 = s[:i] + probe + s[i:]
open(r"E:\lc_boost\work\md_probe.cpp", "w", encoding="utf-8").write(s2)
put(c, r"E:\lc_boost\work\md_probe.cpp", f"{R}/src/md_probe.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_probe src/md_probe.cpp 2>&1 | grep error | head -4; ls bin/md_probe 2>/dev/null && for cs in large_small_00 fft_killer_00; do echo "== $cs"; ./bin/md_probe < cases_md/$cs.in > /dev/null; done', timeout=900)
print(o.strip()[:800])
print(run(c, f'cd {R} && taskset -c 0 perf stat -e page-faults -x, -- ./bin/md_probe < cases_md/large_small_00.in > /dev/null 2>/tmp/pp.txt; grep -E "PROBE|page-faults" /tmp/pp.txt | head -8')[1].strip()[:500])
c.close()
