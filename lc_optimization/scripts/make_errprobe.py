"""Error probe: report max |v-round(v)| and max |v| after inverse FFT, for a given forced k."""
import sys

src = open(r"E:\lc_boost\deliver\MUL_HEX_v2.cpp", encoding="utf-8").read()
src = src.replace('#include <cstring>', '#include <cstring>\n#include <cstdio>', 1)

# force k via macro
old = """static inline int pick_k(size_t u) {"""
assert old in src
src = src.replace(old, """static inline int pick_k(size_t u) {
#ifdef FORCE_K
    return FORCE_K;
#endif""", 1)

# error report right before merge
old2 = "    merge_b2(c, FB, u, k);"
assert old2 in src
src = src.replace(old2, r'''    {
        double worst = 0, mx = 0;
        for (size_t i = 0; i < u; ++i) {
            double v = FB[i];
            double e = v - (double)(long long)(v + 0.5);
            if (e < 0) e = -e;
            if (e > worst) worst = e;
            if (v > mx) mx = v;
        }
        fprintf(stderr, "[err] k=%d lm=%u u=%zu maxcoef=%.3e maxfrac=%.3e\n", k, lm, u, mx, worst);
    }
''' + old2, 1)

open(r"E:\lc_boost\work\errprobe.cpp", "w", encoding="utf-8").write(src)
print("wrote errprobe.cpp")
