"""用真实 fft::twg 重跑 8! store-order 穷举 (scalar bf3 + 真实 twiddle 表)。"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
src = open(r"E:\lc_boost\work\v7.cpp", encoding="utf-8").read()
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
using cd = std::complex<double>;
static int N;
static cd TGW[1 << 14];
static void dft8s(const cd* a, cd* o) {
    for (int j = 0; j < 8; ++j) { cd s = 0; for (int i = 0; i < 8; ++i) s += a[i] * std::polar(1.0, -TP * (double)((i * j) % 8) / 8.0); o[j] = s; }
}
static void bf3s(cd* s, int q, cd Wa, cd Wb, cd Wc, const int* pi) {
    cd W[8]; W[1] = Wc; W[2] = Wb; W[4] = Wa; W[3] = Wb * Wc; W[5] = Wa * Wc; W[6] = Wa * Wb; W[7] = Wa * Wb * Wc;
    for (int p = 0; p < q; ++p) {
        cd x[8], a[8], o[8];
        for (int i = 0; i < 8; ++i) x[i] = s[p + i * q];
        a[0] = x[0];
        for (int i = 1; i < 8; ++i) a[i] = x[i] * W[i];
        dft8s(a, o);
        for (int i = 0; i < 8; ++i) s[p + pi[i] * q] = o[i];
    }
}
static void rec8s(cd* d, int n, int bb, const int* pi) {
    if (n <= 2) { if (n == 2) { cd a = d[0], b = d[1]; d[0] = a + b; d[1] = a - b; } return; }
    if (n == 8) {
        if (bb == 0) bf3s(d, 1, 1.0, 1.0, 1.0, pi); else bf3s(d, 1, TGW[bb], TGW[2*bb], TGW[4*bb], pi);
        return;
    }
    int q = n / 8;
    if (bb == 0) bf3s(d, q, 1.0, 1.0, 1.0, pi); else bf3s(d, q, TGW[bb], TGW[2*bb], TGW[4*bb], pi);
    for (int i = 0; i < 8; ++i) rec8s(d + i * q, q, bb * 8 + i, pi);
}
static double testp(const int* pi, int n, const std::vector<cd>& ref, const std::vector<cd>& D) {
    std::vector<cd> z = ref;
    rec8s(z.data(), n, 0, pi);
    double worst = 0;
    for (int k = 0; k < n; ++k) { double bd = 1e30; for (int j = 0; j < n; ++j) bd = std::min(bd, std::abs(z[j] - D[k])); worst = std::max(worst, bd); }
    return worst;
}
int main() {
    const int n = 64;
    N = n;
    fft::resize(n);
    for (int i = 0; i < n; ++i) { fft::cpx t = fft::twg((u32)i); TGW[i] = cd(_mm_cvtsd_f64(t), _mm_cvtsd_f64(_mm_unpackhi_pd(t, t))); }
    std::vector<cd> ref(n), D(n);
    u64 sd = 12345;
    for (int i = 0; i < n; ++i) { sd = sd * 1103515245u + 12345u; double re = (double)((sd >> 8) & 1023) - 512.0;
        sd = sd * 1103515245u + 12345u; double im = (double)((sd >> 8) & 1023) - 512.0; ref[i] = cd(re, im); }
    for (int k = 0; k < n; ++k) { cd s = 0; for (int t = 0; t < n; ++t) s += ref[t] * std::polar(1.0, -TP * (double)t * (double)k / (double)n); D[k] = s; }
    int idx[8] = {0,1,2,3,4,5,6,7}, best[8] = {0};
    double bestErr = 1e30; int hits = 0;
    do {
        double e = testp(idx, n, ref, D);
        if (e < bestErr) { bestErr = e; memcpy(best, idx, sizeof best); }
        if (e < 1e-6) { ++hits; printf("HIT pi=[%d %d %d %d %d %d %d %d] err=%.2e\n", idx[0],idx[1],idx[2],idx[3],idx[4],idx[5],idx[6],idx[7], e); }
    } while (std::next_permutation(idx, idx + 8));
    printf("hits=%d  best=%.3e at [%d %d %d %d %d %d %d %d]\n", hits, bestErr,
           best[0],best[1],best[2],best[3],best[4],best[5],best[6],best[7]);
    return 0;
}
'''.replace("__NS__", ns)
open(r"E:\lc_boost\work\bfsearch2.cpp", "w", encoding="utf-8").write(prog)
put(c, r"E:\lc_boost\work\bfsearch2.cpp", f"{R}/src/bfsearch2.cpp")
rc, o, e = run(c, f"cd {R} && {CXX} -o bin/bfsearch2 src/bfsearch2.cpp 2>&1 | grep -E 'error' | head -3; test -f bin/bfsearch2 && echo BUILD_OK", timeout=600)
print(o.strip()[-150:])
print(run(c, f"cd {R} && timeout 300 ./bin/bfsearch2 2>&1 | tail -6", timeout=400)[1])
c.close()
