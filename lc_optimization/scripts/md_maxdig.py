import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/md_prof")
s = open(r"E:\lc_boost\work\md_v13.cpp", encoding="utf-8").read()
# 全局计时器
s = s.replace("#include <cstdint>",
              "#include <cstdint>\n#include <x86intrin.h>\n#include <cstdio>\n"
              "static unsigned long long g_parse=0, g_mul=0, g_out=0, g_total=0;", 1)
# main 入口
i = s.index("int main() {")
j = s.index("{", i) + 1
s = s[:j] + "\n    const unsigned long long _t_all = __rdtsc();" + s[j:]
# 解析: readFromCursor 前后
s = s.replace("            iCursor += (sa = *iCursor == '-'), readFromCursor(a);",
              "            { const unsigned long long _p0 = __rdtsc(); iCursor += (sa = *iCursor == '-'); readFromCursor(a); g_parse += __rdtsc() - _p0; }", 1)
s = s.replace("            iCursor += (sb = *iCursor == '-'), readFromCursor(b);",
              "            { const unsigned long long _p0 = __rdtsc(); iCursor += (sb = *iCursor == '-'); readFromCursor(b); g_parse += __rdtsc() - _p0; }", 1)
# 乘法
s = s.replace("            a *= b;", "            { const unsigned long long _m0 = __rdtsc(); a *= b; g_mul += __rdtsc() - _m0; }", 1)
# 输出
s = s.replace("    oflush(out);", "    { const unsigned long long _o0 = __rdtsc(); oflush(out); g_out += __rdtsc() - _o0; }", 1)
k = s.rstrip().rfind("return 0;")
s = s[:k] + ('g_total = __rdtsc() - _t_all; '
             'fprintf(stderr, "PROF total=%llu parse=%llu mul=%llu out=%llu other=%llu\\n",'
             ' g_total, g_parse, g_mul, g_out, g_total-g_parse-g_mul-g_out);\n    ') + s[k:]
open(r"E:\lc_boost\work\md_prof.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_prof.cpp", f"{R}/src/md_prof.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_prof src/md_prof.cpp 2>&1 | grep -E "error" | head -5; ls bin/md_prof 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-200:])
if "BUILD_OK" in o:
    for cs in ["max_digit_00", "max_max_06", "fft_killer_00"]:
        out = run(c, f"cd {R} && ./bin/md_prof < cases_md/{cs}.in > /dev/null 2>&1 | true; ./bin/md_prof < cases_md/{cs}.in 2>&1 >/dev/null | grep PROF")[1]
        print(f"  {cs:14s} {out.strip()[:160]}")
    # 顺便报 cycles
    print("--- cycles (5 rep min) ---")
    for cs in ["max_digit_00", "max_max_06"]:
        rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/deliver_dec_v13 < cases_md/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done")
        d = {}
        for line in (o2 + e2).splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit() and p[2] in ("cycles", "instructions"):
                d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
        print(f"  {cs:14s} cycles={d.get('cycles',0)/1e6:7.2f}M ins={d.get('instructions',0)/1e6:7.1f}M")
c.close()
