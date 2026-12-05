"""硬门槛: 用「朴素 DFT 反解 P(slot) -> partner=P^-1(n-P)」的方法,
   在**现有 radix-4** 上复现 pointwise 的配对公式; 复现不出来说明方法有误。
   同时把 P(slot) 与配对表打印出来, 供 radix-8 对照。"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
src = open(r"E:\lc_boost\deliver\MUL_HEX_v6.cpp", encoding="utf-8").read()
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
static constexpr u32 LMMAX = 1u << 21;
static double FB[LMMAX], GB[LMMAX];

__NS__

static fft::cpx Z[1 << 16], REF[1 << 16];

int main(int argc, char** argv) {
    const u32 n = (argc > 1) ? (u32)atoi(argv[1]) : 64u;
    const double TP = 6.283185307179586476925286766559;
    u64 sd = 1234567;
    for (u32 i = 0; i < n; ++i) {
        sd = sd * 6364136223846793005ULL + 1442695040888963407ULL;
        double re = (double)(sd & 1023) - 512.0, im = (double)((sd >> 20) & 1023) - 512.0;
        Z[i] = _mm_set_pd(im, re); REF[i] = Z[i];
    }
    fft::resize(n);
    fft::difRec((fft::cpx*)Z, n, 0);
    // 朴素 DFT: D[k] = sum_t REF[t] * exp(-2pi i t k / n)
    static double Dr[1 << 16], Di[1 << 16];
    for (u32 k = 0; k < n; ++k) {
        double rr = 0, ri = 0;
        for (u32 t = 0; t < n; ++t) {
            double an = -TP * (double)t * (double)k / (double)n;
            double cc = cos(an), ss = sin(an);
            double tr = _mm_cvtsd_f64(REF[t]), ti = _mm_cvtsd_f64(_mm_unpackhi_pd(REF[t], REF[t]));
            rr += tr * cc - ti * ss;
            ri += tr * ss + ti * cc;
        }
        Dr[k] = rr; Di[k] = ri;
    }
    // 反解 P(slot): 每个槽位匹配哪个频点
    static int P[1 << 16], partner[1 << 16], slotOf[1 << 16];
    for (u32 j = 0; j < n; ++j) {
        double gr = _mm_cvtsd_f64(Z[j]), gi = _mm_cvtsd_f64(_mm_unpackhi_pd(Z[j], Z[j]));
        int best = -1; double bd = 1e30;
        for (u32 k = 0; k < n; ++k) {
            double d = fmax(fabs(gr - Dr[k]), fabs(gi - Di[k]));
            if (d < bd) { bd = d; best = (int)k; }
        }
        P[j] = best;
        if (bd > 1e-6) printf("  !! slot %u no match (err %.2e)\n", j, bd);
    }
    for (u32 j = 0; j < n; ++j) slotOf[P[j]] = (int)j;
    for (u32 j = 0; j < n; ++j) partner[j] = (u32)slotOf[(n - P[j]) % n];

    // 方法自检: 现有 pointwise 的配对公式是否被复现?
    //   公式: 对 bs = 2,4,...,n/2, 块 [bs,2bs) 内首尾镜像; F[0]/F[1] 特例(0 与 n/2 频点)
    static int pred[1 << 16];
    for (u32 j = 0; j < n; ++j) pred[j] = -1;
    for (u32 bs = 2; bs != n; bs <<= 1)
        for (u32 f = bs; f < 2 * bs && f < n; ++f) pred[f] = (int)(3 * bs - 1 - f);
    int bad = 0;
    for (u32 j = 2; j < n; ++j) if ((u32)pred[j] != partner[j]) {
        if (bad < 8) printf("  mismatch j=%u pred=%d partner=%u (P[j]=%d P[partner]=%d)\n",
                            j, pred[j], partner[j], P[j], P[partner[j]]);
        ++bad;
    }
    printf("n=%u  P 反解 + 配对公式复现: %s (mismatch %d / %u)\n",
           n, bad ? "**FAIL**" : "OK", bad, n - 2);
    if (n <= 64) {
        printf("  P[slot]: ");
        for (u32 j = 0; j < n; ++j) printf("%d%s", P[j], j + 1 == n ? "\n" : ",");
        printf("  partner: ");
        for (u32 j = 0; j < n; ++j) printf("%u%s", partner[j], j + 1 == n ? "\n" : ",");
    }
    return 0;
}
'''.replace("__NS__", ns)
open(r"E:\lc_boost\work\pair.cpp", "w", encoding="utf-8").write(prog)
put(c, r"E:\lc_boost\work\pair.cpp", f"{R}/src/pair.cpp")
rc, o, e = run(c, f"cd {R} && {CXX} -o bin/pair src/pair.cpp 2>&1 | grep error | head -5; test -f bin/pair && echo BUILD_OK", timeout=600)
print(o.strip()[-150:])
for n in [16, 32, 64, 256]:
    print(run(c, f"cd {R} && ./bin/pair {n}")[1])
c.close()
