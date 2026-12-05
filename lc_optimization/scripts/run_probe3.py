import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"

# ---------- 1) 真实 profile: v4 在 fft_killer_00 上 ----------
put(c, r"E:\lc_boost\deliver\MUL_HEX_v4.cpp", f"{R}/src/v4g.cpp")
run(c, f"cd {R} && {CXX} -g -o bin/v4g src/v4g.cpp 2>/dev/null; echo built")
for ev, tag in [("cycles", "cyc"), ("instructions", "ins")]:
    rc, o, e = run(c, f"cd {R} && perf record -e {ev} -F 9999 -o /tmp/p4_{tag}.data -- ./bin/v4g < cases_mh/fft_killer_00.in > /dev/null 2>/dev/null; "
                      f"perf report -i /tmp/p4_{tag}.data --sort=symbol --stdio 2>/dev/null | sed -n '10,26p'")
    print(f"=== {ev} ===")
    print(o)

# ---------- 2) 路径审计: fk 用的是哪条路? 何时调用 pointwise_cross? ----------
src = open(r"E:\lc_boost\deliver\MUL_HEX_v4.cpp", encoding="utf-8").read()
src = src.replace('#include <cstring>', '#include <cstring>\n#include <cstdio>', 1)
anchor = "    // ---- 混合 radix 路径"
assert anchor in src
src = src.replace(anchor, '''    fprintf(stderr, "[path] u=%zu k=%d lm=%u ts=%u path=%d deep=%d\\n", u, k, lm, ts, path, (int)deep);
''' + anchor, 1)
open(r"E:\lc_boost\work\v4path.cpp", "w", encoding="utf-8").write(src)
put(c, r"E:\lc_boost\work\v4path.cpp", f"{R}/src/v4path.cpp")
run(c, f"cd {R} && {CXX} -o bin/v4path src/v4path.cpp 2>/dev/null; echo built")
for case in ["fft_killer_00", "large_00", "medium_00", "power_00", "small_00", "zero_00"]:
    rc, o, e = run(c, f"cd {R} && ./bin/v4path < cases_mh/{case}.in > /dev/null 2>&1 >/dev/null; "
                      f"./bin/v4path < cases_mh/{case}.in 2>&1 >/dev/null | sort | uniq -c | sort -rn | head -4")
    print(f"-- {case}: {o.strip()[:400]}")

# ---------- 3) 强制 k=17 (radix-3, lm=786432) 的速度上限 (输出不正确, 只测速) ----------
src2 = open(r"E:\lc_boost\deliver\MUL_HEX_v4.cpp", encoding="utf-8").read()
old = "static inline int pick_k(size_t u) {"
assert old in src2
src2 = src2.replace(old, "static inline int pick_k(size_t u) {\n#ifdef FORCE_K\n    return FORCE_K;\n#endif", 1)
open(r"E:\lc_boost\work\v4k17.cpp", "w", encoding="utf-8").write(src2)
put(c, r"E:\lc_boost\work\v4k17.cpp", f"{R}/src/v4k17.cpp")
rc, o, e = run(c, f"cd {R} && {CXX} -DFORCE_K=17 -o bin/v4k17 src/v4k17.cpp 2>/dev/null; test -f bin/v4k17 && echo OK")
print("k17 build:", o.strip())
for case in ["fft_killer_00", "max_max_00", "large_small_00"]:
    r = mh.measure(c, "v4k17", case, 3)
    r0 = mh.measure(c, "deliver_v4", case, 3)
    print(f"{case:16s} v4={r0.get('cycles',0):,}  k17_radix3={r.get('cycles',0):,}  ({(r.get('cycles',0)-r0.get('cycles',0))/max(1,r0.get('cycles',0))*100:+.2f}%)  ins={r.get('instructions',0):,}")
c.close()
