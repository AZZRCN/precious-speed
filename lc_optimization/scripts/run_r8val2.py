"""步骤1-2: π=[0,7,3,5,1,6,2,4] 写入 bf3Fwd/bf3Inv; 验证 fwd + 往返; 反解 P 与 partner。"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
src = open(r"E:\lc_boost\work\v7.cpp", encoding="utf-8").read()

# ---- π 写进 store ----
src = src.replace("""            dft8v(a, o);
            for (int i = 0; i < 8; ++i) _mm256_storeu_pd((double*)(p + (size_t)i * q), o[i]);""",
"""            dft8v(a, o);
            for (int i = 0; i < 8; ++i) _mm256_storeu_pd((double*)(p + (size_t)PI8[i] * q), o[i]);""", 1)
# ---- 逆: 按 π 读, 自然写 ----
src = src.replace("""            __m256d x[8], o[8], y[8];
            for (int i = 0; i < 8; ++i) x[i] = _mm256_loadu_pd((const double*)(p + (size_t)i * q));
            idft8v(x, o);
            y[0] = o[0];
            y[1] = cmulv(o[1], W1); y[2] = cmulv(o[2], W2); y[3] = cmulv(o[3], W3);
            y[4] = cmulv(o[4], W4); y[5] = cmulv(o[5], W5); y[6] = cmulv(o[6], W6); y[7] = cmulv(o[7], W7);
            for (int i = 0; i < 8; ++i) _mm256_storeu_pd((double*)(p + (size_t)i * q), y[i]);""",
"""            __m256d x[8], o[8], y[8];
            for (int i = 0; i < 8; ++i) x[i] = _mm256_loadu_pd((const double*)(p + (size_t)PI8[i] * q));
            idft8v(x, o);
            y[0] = o[0];
            y[1] = cmulv(o[1], W1); y[2] = cmulv(o[2], W2); y[3] = cmulv(o[3], W3);
            y[4] = cmulv(o[4], W4); y[5] = cmulv(o[5], W5); y[6] = cmulv(o[6], W6); y[7] = cmulv(o[7], W7);
            for (int i = 0; i < 8; ++i) _mm256_storeu_pd((double*)(p + (size_t)i * q), y[i]);""", 1)
# ---- PI8 常量 ----
src = src.replace("    static const double SQRT1_2_8 = 0.70710678118654752440084436210485;",
                  "    static const double SQRT1_2_8 = 0.70710678118654752440084436210485;\n"
                  "    // store order: 40320 个排列里唯一通过的那个 (3 层融合的 digit-reversed 序)\n"
                  "    static const int PI8[8] = {0, 7, 3, 5, 1, 6, 2, 4};", 1)
assert "PI8[8]" in src and "PI8[i] * q" in src
open(r"E:\lc_boost\work\v7.cpp", "w", encoding="utf-8").write(src)
print("patched v7.cpp with PI8")

i0 = src.index("namespace fft {")
i1 = src.index("}  // namespace fft") + len("}  // namespace fft")
ns = src[i0:i1]

prog = r'''
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cstdio>
#include <cmath>
#include <complex>
#include <vector>
#include <math.h>
#include <immintrin.h>
using u32 = uint32_t;
using u64 = uint64_t;
using u128 = __uint128_t;
#ifndef FFT_LEAF_LOG
#define FFT_LEAF_LOG 9
#endif
__NS__
static const double TP = 6.283185307179586476925286766559;
static double B[1 << 20], Dr[1 << 19], Di[1 << 19];
static int P[1 << 19], slotOf[1 << 19], partner[1 << 19];

int main(int argc, char** argv) {
    const u32 n = (argc > 1) ? (u32)atoi(argv[1]) : 64u;
    u64 sd = 1234567;
    for (u32 i = 0; i < n; ++i) {
        sd = sd * 6364136223846793005ULL + 1442695040888963407ULL;
        B[2*i] = (double)(sd & 1023) - 512.0;
        B[2*i+1] = (double)((sd >> 20) & 1023) - 512.0;
        Dr[i] = B[2*i]; Di[i] = B[2*i+1];
    }
    fft::resize(n);
    // forward
    fft::difRec8((fft::cpx*)B, n, 0);
    static double Er[1 << 19], Ei[1 << 19];
    for (u32 k = 0; k < n; ++k) {
        double rr = 0, ri = 0;
        for (u32 t = 0; t < n; ++t) {
            double an = -TP * (double)t * (double)k / (double)n;
            double cc = cos(an), ss = sin(an);
            rr += Dr[t] * cc - Di[t] * ss;
            ri += Dr[t] * ss + Di[t] * cc;
        }
        Er[k] = rr; Ei[k] = ri;
    }
    double worst = 0;
    for (u32 j = 0; j < n; ++j) {
        int best = -1; double bd = 1e30;
        for (u32 k = 0; k < n; ++k) {
            double d = fmax(fabs(B[2*j] - Er[k]), fabs(B[2*j+1] - Ei[k]));
            if (d < bd) { bd = d; best = (int)k; }
        }
        P[j] = best; worst = fmax(worst, bd);
    }
    for (u32 j = 0; j < n; ++j) slotOf[P[j]] = (int)j;
    for (u32 j = 0; j < n; ++j) partner[j] = (u32)slotOf[(n - P[j]) % n];
    // 往返: inverse 后应与原输入成 n 倍
    static double C[1 << 20];
    memcpy(C, B, 2 * n * 8);
    fft::ditRec8((fft::cpx*)C, n, 0);
    double rterr = 0;
    for (u32 i = 0; i < n; ++i) rterr = fmax(rterr, fabs(C[2*i] / n - Dr[i])), rterr = fmax(rterr, fabs(C[2*i+1] / n - Di[i]));
    printf("n=%u fwd_err=%.2e (P双射:%s)  往返_err=%.2e %s\n", n, worst,
           ({int ok=1; static int seen[1<<19]; memset(seen,0,n*sizeof(int)); for(u32 j=0;j<n;++j){if(seen[P[j]])ok=0;seen[P[j]]=1;} ok?"OK":"BAD";}),
           rterr, rterr < 1e-6 ? "OK" : "**BAD**");
    printf("  P[0..15]: "); for (u32 j = 0; j < n && j < 16; ++j) printf("%d ", P[j]);
    printf("\n  partner[0..15]: "); for (u32 j = 0; j < n && j < 16; ++j) printf("%u ", partner[j]);
    // 检查 partner 的结构: 是否对某个 bs 序列满足"块内镜像"
    printf("\n  mirror 结构: ");
    u32 j0 = 0;
    while (j0 < n) {
        // 找以 j0 起、长度 L 的块, 使得块内 partner 是镜像
        u32 L = 1, bestL = 0;
        for (u32 cand = 1; j0 + cand <= n; cand *= 2) {
            int ok = 1;
            for (u32 f = j0; f < j0 + cand; ++f) if (partner[f] != j0 + j0 + cand - 1 - f) { ok = 0; break; }
            if (ok) bestL = cand;
        }
        for (u32 cand = 1; j0 + cand <= n; cand *= 8) {
            int ok = 1;
            for (u32 f = j0; f < j0 + cand; ++f) if (partner[f] != j0 + j0 + cand - 1 - f) { ok = 0; break; }
            if (ok && cand > bestL) bestL = cand;
        }
        if (!bestL) { printf("[%u..] ?  ", j0); ++j0; }
        else { printf("[%u,%u)  ", j0, j0 + bestL); j0 += bestL; }
    }
    printf("\n");
    return 0;
}
'''.replace("__NS__", ns)
open(r"E:\lc_boost\work\r8val2.cpp", "w", encoding="utf-8").write(prog)
put(c, r"E:\lc_boost\work\r8val2.cpp", f"{R}/src/r8val2.cpp")
rc, o, e = run(c, f"cd {R} && {CXX} -o bin/r8val2 src/r8val2.cpp 2>&1 | grep -E 'error' | head -5; test -f bin/r8val2 && echo BUILD_OK", timeout=600)
print(o.strip()[-250:])
for n in [64, 128, 512]:
    print(run(c, f"cd {R} && ./bin/r8val2 {n}", timeout=300)[1])
c.close()
