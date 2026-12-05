import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"

src = open(r"E:\lc_boost\work\v10.cpp", encoding="utf-8").read()
src = src.replace('#include <cstring>', '#include <cstring>\n#include <cstdio>', 1)
anchor = "    // ---- 混合 radix 路径"
assert anchor in src
src = src.replace(anchor, '''    fprintf(stderr, "[path] u=%zu k=%d lm=%u ts=%u path=%d deep=%d ta=%zu tb=%zu\\n",
            u, k, lm, ts, path, (int)deep, ta, tb);
''' + anchor, 1)
# maxfrac: 在 merge 之前统计 (只对 lm <= 2^20 的 case 便宜)
old = "    merge_b2(c, FB, u, k);"
assert old in src
src = src.replace(old, '''    {
        double worst = 0, mx = 0;
        for (size_t z = 0; z < u; ++z) {
            double v = FB[z];
            double e = v - (double)(long long)(v + 0.5);
            if (e < 0) e = -e;
            if (e > worst) worst = e;
            if (v > mx) mx = v;
        }
        fprintf(stderr, "[err] k=%d lm=%u u=%zu maxcoef=%.3e maxfrac=%.3e\\n", k, lm, u, mx, worst);
    }
''' + old, 1)
open(r"E:\lc_boost\work\v10dbg.cpp", "w", encoding="utf-8").write(src)
put(c, r"E:\lc_boost\work\v10dbg.cpp", f"{R}/src/v10dbg.cpp")
print(run(c, f"cd {R} && {CXX} -o bin/v10dbg src/v10dbg.cpp 2>/dev/null; test -f bin/v10dbg && echo OK")[1].strip())
for case in ["fft_killer_00", "large_small_00"]:
    print("==", case)
    rc, o, e = run(c, f"cd {R} && ./bin/v10dbg < cases_mh/{case}.in > /tmp/o.txt 2>&1 >/dev/null | grep -E 'path|err'; "
                      f"cmp -s /tmp/o.txt cases_mh/{case}.out && echo AC || echo BAD")
    print(o.strip()[:600])
# 同时看 k=17 是否是 path 3
c.close()
