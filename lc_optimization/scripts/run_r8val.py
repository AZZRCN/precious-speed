"""验证 radix-8 变换 + 反解其排列与 pointwise 配对 (含 8^m 与 8^m·2 两种尺寸)。"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"

src = open(r"E:\lc_boost\work\v7.cpp", encoding="utf-8").read()
# base case 修正
src = src.replace("""    static void difRec8(cpx* d, u32 n, u32 bb) {
        if (n == 2) { bfPlain(d, 1); return; }""",
"""    static void difRec8(cpx* d, u32 n, u32 bb) {
        if (n <= 2) { if (n == 2) bfPlain(d, 1); return; }""", 1)
src = src.replace("""        const u32 q = n >> 3, b8 = bb << 3;
        if (bb == 0) bf3Fwd(d, q, twg(1), twg(2), twg(4));""",
"""        if (n == 8) { if (bb == 0) bf3Fwd(d, 1, twg(1), twg(2), twg(4));
                      else bf3Fwd(d, 1, twg(bb), twg(bb << 1), twg(bb << 2)); return; }
        const u32 q = n >> 3, b8 = bb << 3;
        if (bb == 0) bf3Fwd(d, q, twg(1), twg(2), twg(4));""", 1)
src = src.replace("""    static void ditRec8(cpx* d, u32 n, u32 bb) {
        if (n == 2) { bfPlain(d, 1); return; }""",
"""    static void ditRec8(cpx* d, u32 n, u32 bb) {
        if (n <= 2) { if (n == 2) bfPlain(d, 1); return; }""", 1)
src = src.replace("""        const u32 q = n >> 3, b8 = bb << 3;
        for (u32 i = 0; i < 8; ++i) ditRec8(d + (size_t)i * q, q, b8 | i);""",
"""        if (n == 8) { if (bb == 0) bf3Inv(d, 1, twg(1), twg(2), twg(4));
                      else bf3Inv(d, 1, twg(bb), twg(bb << 1), twg(bb << 2)); return; }
        const u32 q = n >> 3, b8 = bb << 3;
        for (u32 i = 0; i < 8; ++i) ditRec8(d + (size_t)i * q, q, b8 | i);""", 1)
assert "n <= 2" in src and "if (n == 8)" in src
open(r"E:\lc_boost\work\v7.cpp", "w", encoding="utf-8").write(src)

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
int main(int argc, char** argv) {
    const u32 n = (argc > 1) ? (u32)atoi(argv[1]) : 64u;
    static double B[1 << 18];
    static double Dr[1 << 18], Di[1 << 18];
    u64 sd = 1234567;
    for (u32 i = 0; i < n; ++i) {
        sd = sd * 6364136223846793005ULL + 1442695040888963407ULL;
        B[2*i] = (double)(sd & 1023) - 512.0;
        B[2*i+1] = (double)((sd >> 20) & 1023) - 512.0;
    }
    for (u32 i = 0; i < n; ++i) { Dr[i] = B[2*i]; Di[i] = B[2*i+1]; }   // 参照 (未变换)
    fft::resize(n);
    fft::difRec8((fft::cpx*)B, n, 0);
    // 朴素 DFT
    static double Er[1 << 18], Ei[1 << 18];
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
    static int P[1 << 18], slotOf[1 << 18], partner[1 << 18];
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
    printf("n=%u  difRec8 vs naive DFT: max_err=%.3e %s | ", n, worst, worst < 1e-6 ? "OK" : "**BAD**");
    {   int ok = 1; static int seen[1 << 18]; memset(seen, 0, n * sizeof(int));
        for (u32 j = 0; j < n; ++j) { if (seen[P[j]]) ok = 0; seen[P[j]] = 1; }
        printf("P 双射: %s\n", ok ? "OK" : "**BAD**"); }
    printf("  P[0..15]: ");
    for (u32 j = 0; j < n && j < 16; ++j) printf("%d ", P[j]);
    printf("\n  partner[0..15]: ");
    for (u32 j = 0; j < n && j < 16; ++j) printf("%u ", partner[j]);
    // 试配对公式: 块 [bs, 8bs) 镜像, bs = 8^k (纯 8^m) 或含 2 的混合
    printf("\n  候选A (bs=8^k, 块[bs,8bs), partner=9bs-1-f): ");
    {
        int ok = 1; u32 f = 0;
        for (u32 bs = 1; bs < n; bs *= 8) {
            u32 lo = bs, hi = (8 * bs <= n) ? 8 * bs : n;
            for (u32 q2 = lo; q2 < hi; ++q2) if (partner[q2] != (lo + hi - 1 - q2)) { ok = 0; break; }
            if (!ok) break;
        }
        printf("%s\n", ok ? "OK" : "NO");
    }
    printf("  候选B (bs=2*8^k, 块[bs,16bs)? 试 2,16,128,...): ");
    {
        int ok = 1;
        for (u32 bs = 2; bs < n; bs *= 8) {
            u32 lo = bs, hi = (8 * bs <= n) ? 8 * bs : n;
            for (u32 q2 = lo; q2 < hi; ++q2) if (partner[q2] != (lo + hi - 1 - q2)) { ok = 0; break; }
            if (!ok) break;
        }
        printf("%s\n", ok ? "OK" : "NO");
    }
    return 0;
}
'''.replace("__NS__", ns)
open(r"E:\lc_boost\work\r8val.cpp", "w", encoding="utf-8").write(prog)
put(c, r"E:\lc_boost\work\r8val.cpp", f"{R}/src/r8val.cpp")
rc, o, e = run(c, f"cd {R} && {CXX} -o bin/r8val src/r8val.cpp 2>&1 | grep -E 'error' | head -5; test -f bin/r8val && echo BUILD_OK", timeout=600)
print(o.strip()[-200:])
for n in [64, 128, 512]:
    print(run(c, f"cd {R} && ./bin/r8val {n}")[1])
c.close()
