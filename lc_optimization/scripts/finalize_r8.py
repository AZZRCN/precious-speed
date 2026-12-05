"""最后一轮: 把三处修复合并进 work/v7.cpp 本体, 然后只跑 cmp_r8b。"""
import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = mh.connect()
src = open(r"E:\lc_boost\work\v7.cpp", encoding="utf-8").read()

# ---------- 1) bf3Fwd / bf3Inv 加 q=1 标量尾 ----------
def add_tail(src, fname, is_inv):
    i = src.index(f"static inline void {fname}(cpx* s, u32 q, cpx Wa, cpx Wb, cpx Wc) {{")
    j = src.index("\n    }", i)                      # 函数结尾 (缩进 4 的 '}')
    body = src[i:j]
    if "if (p != e) {   // q odd" in body:
        return src
    if is_inv:
        tail = """
        if (p != e) {   // q odd tail (n==8 level)
            __m256d x[8], o[8], y[8];
            for (int i = 0; i < 8; ++i) {
                __m128d v = _mm_loadu_pd((const double*)(p + (size_t)PI8[i] * q));
                x[i] = _mm256_set_m128d(v, v);
            }
            idft8v(x, o);
            y[0] = o[0];
            y[1] = cmulv(o[1], W1); y[2] = cmulv(o[2], W2); y[3] = cmulv(o[3], W3);
            y[4] = cmulv(o[4], W4); y[5] = cmulv(o[5], W5); y[6] = cmulv(o[6], W6); y[7] = cmulv(o[7], W7);
            for (int i = 0; i < 8; ++i) _mm_storeu_pd((double*)(p + (size_t)i * q), _mm256_castpd256_pd128(y[i]));
        }"""
    else:
        tail = """
        if (p != e) {   // q odd tail (n==8 level)
            __m256d x[8], a[8], o[8];
            for (int i = 0; i < 8; ++i) {
                __m128d v = _mm_loadu_pd((const double*)(p + (size_t)i * q));
                x[i] = _mm256_set_m128d(v, v);
            }
            a[0] = x[0];
            a[1] = cmulv(x[1], W1); a[2] = cmulv(x[2], W2); a[3] = cmulv(x[3], W3);
            a[4] = cmulv(x[4], W4); a[5] = cmulv(x[5], W5); a[6] = cmulv(x[6], W6); a[7] = cmulv(x[7], W7);
            dft8v(a, o);
            for (int i = 0; i < 8; ++i) _mm_storeu_pd((double*)(p + (size_t)PI8[i] * q), _mm256_castpd256_pd128(o[i]));
        }"""
    return src[:j] + tail + src[j:]

src = add_tail(src, "bf3Fwd", False)
src = add_tail(src, "bf3Inv", True)
assert src.count("q odd tail") == 2, src.count("q odd tail")

# ---------- 2) difRec8 / ditRec8 整体重写 (含 n==8 + ONE=1+0i) ----------
def replace_fn(src, name, newtext):
    i = src.index(f"static void {name}(cpx* d, u32 n, u32 bb) {{")
    # 找到匹配的收尾 "\n    }"
    j = src.index("\n    }\n", i) + len("\n    }\n")
    return src[:i] + newtext + src[j:]

ONE = "    // cpx 约定是 _mm_set_pd(im, re) -> 1+0i 必须是 (0.0, 1.0)\n    static const cpx ONE8 = []{ return _mm_set_pd(0.0, 1.0); }();\n"
src = src.replace("    // store order: 40320 个排列里唯一通过的那个", ONE + "    // store order: 40320 个排列里唯一通过的那个", 1)

new_dif = """static void difRec8(cpx* d, u32 n, u32 bb) {
        if (n <= 2) { if (n == 2) bfPlain(d, 1); return; }
        if (n == 8) {
            if (bb == 0) bf3Fwd(d, 1, ONE8, ONE8, ONE8);
            else bf3Fwd(d, 1, twg(bb), twg(bb << 1), twg(bb << 2));
            return;
        }
        const u32 q = n >> 3, b8 = bb << 3;
        if (bb == 0) bf3Fwd(d, q, ONE8, ONE8, ONE8);
        else bf3Fwd(d, q, twg(bb), twg(bb << 1), twg(bb << 2));
        for (u32 i = 0; i < 8; ++i) difRec8(d + (size_t)i * q, q, b8 | i);
    }
"""
new_dit = """static void ditRec8(cpx* d, u32 n, u32 bb) {
        if (n <= 2) { if (n == 2) bfPlain(d, 1); return; }
        if (n == 8) {
            if (bb == 0) bf3Inv(d, 1, ONE8, ONE8, ONE8);
            else bf3Inv(d, 1, twg(bb), twg(bb << 1), twg(bb << 2));
            return;
        }
        const u32 q = n >> 3, b8 = bb << 3;
        for (u32 i = 0; i < 8; ++i) ditRec8(d + (size_t)i * q, q, b8 | i);
        if (bb == 0) bf3Inv(d, q, ONE8, ONE8, ONE8);
        else bf3Inv(d, q, twg(bb), twg(bb << 1), twg(bb << 2));
    }
"""
src = replace_fn(src, "difRec8", new_dif)
src = replace_fn(src, "ditRec8", new_dit)
assert "ONE8" in src and src.count("static const cpx ONE8") == 1
open(r"E:\lc_boost\work\v7.cpp", "w", encoding="utf-8").write(src)
print("consolidated v7.cpp: tails + n==8 + ONE8, PI8 count:", src.count("static const int PI8[8]"))

# ---------- 3) 生成并运行 cmp harness ----------
ns = src[src.index("namespace fft {"):src.index("}  // namespace fft") + len("}  // namespace fft")]
old = open(r"E:\lc_boost\work\cmp_r8.cpp", encoding="utf-8").read()
body = old[old.index("static const double TP"):]
hdr = """#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cstdio>
#include <cmath>
#include <complex>
#include <vector>
#include <math.h>
#include <immintrin.h>
using u32 = uint32_t; using u64 = uint64_t; using u128 = __uint128_t;
#ifndef FFT_LEAF_LOG
#define FFT_LEAF_LOG 9
#endif
__NS__
"""
open(r"E:\lc_boost\work\cmp_r8c.cpp", "w", encoding="utf-8").write((hdr + body).replace("__NS__", ns))
put(c, r"E:\lc_boost\work\cmp_r8c.cpp", f"{R}/src/cmp_r8c.cpp")
rc, o, e = run(c, f"cd {R} && rm -f bin/cmp_r8c && {CXX} -o bin/cmp_r8c src/cmp_r8c.cpp 2>&1 | grep error | head -4; ls bin/cmp_r8c 2>/dev/null || echo NOBIN", timeout=600)
print("BUILD:", o.strip()[:300])
print(run(c, f"cd {R} && ./bin/cmp_r8c 2>&1 | grep -E '^[AB]\\)'", timeout=300)[1])
c.close()
