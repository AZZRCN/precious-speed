"""A: dft8v 2-lane 独立性 vs 朴素 DFT;  B: n=64 向量化 difRec8 vs scalar gold 逐元素比对。"""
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

// ---------- scalar gold (与 bfsearch2 相同) ----------
static int N;
static cd TGW[1 << 14];
static const int GPI[8] = {0, 7, 3, 5, 1, 6, 2, 4};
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

int main() {
    // ---------- A: dft8v 2-lane ----------
    {
        u64 sd = 987654321;
        __m256d x[8], o[8];
        double xin[8][4];
        for (int i = 0; i < 8; ++i) {
            double v[4];
            for (int k = 0; k < 4; ++k) { sd = sd * 1103515245u + 12345u; v[k] = (double)((sd >> 8) & 511) - 256.0; }
            for (int k = 0; k < 4; ++k) xin[i][k] = v[k];
            x[i] = _mm256_loadu_pd(v);
        }
        fft::dft8v(x, o);
        double worst0 = 0, worst1 = 0;
        for (int j = 0; j < 8; ++j) {
            double got[4]; _mm256_storeu_pd(got, o[j]);
            for (int lane = 0; lane < 2; ++lane) {
                cd s = 0;
                for (int i = 0; i < 8; ++i) s += cd(xin[i][2*lane], xin[i][2*lane+1]) * std::polar(1.0, -TP * (double)((i*j)%8)/8.0);
                double e = std::max(fabs(got[2*lane] - s.real()), fabs(got[2*lane+1] - s.imag()));
                if (lane == 0) worst0 = std::max(worst0, e); else worst1 = std::max(worst1, e);
            }
        }
        printf("A) dft8v 2-lane: lane0_err=%.2e lane1_err=%.2e %s\n", worst0, worst1,
               (worst0 < 1e-9 && worst1 < 1e-9) ? "OK" : "**FAIL**");
    }
    // ---------- B: n=64 逐元素比对 ----------
    for (int n : {64, 128}) {
        N = n; fft::resize(n);
        for (int i = 0; i < n; ++i) { fft::cpx t = fft::twg((u32)i); TGW[i] = cd(_mm_cvtsd_f64(t), _mm_cvtsd_f64(_mm_unpackhi_pd(t, t))); }
        static double B[1 << 16], C[1 << 16];
        u64 sd = 1234567;
        for (int i = 0; i < n; ++i) {
            sd = sd * 1103515245u + 12345u; B[2*i] = (double)((sd >> 8) & 1023) - 512.0;
            sd = sd * 1103515245u + 12345u; B[2*i+1] = (double)((sd >> 8) & 1023) - 512.0;
            C[2*i] = B[2*i]; C[2*i+1] = B[2*i+1];
        }
        rec8s((cd*)C, n, 0, GPI);           // gold
        fft::difRec8((fft::cpx*)B, n, 0);   // vectorized
        int bad = 0, first = -1; double worst = 0;
        for (int i = 0; i < 2 * n; ++i) {
            double e = fabs(B[i] - C[i]);
            if (e > 1e-6) { if (first < 0) first = i; ++bad; }
            worst = std::max(worst, e);
        }
        printf("B) n=%d 向量 vs gold: worst=%.3e  first_bad_idx=%d (block=%d, lane=%d, elem=%d)  bad=%d/%d %s\n",
               n, worst, first, first >= 0 ? (first/2) % 8 : -1, first >= 0 ? (first/2) & 1 : -1,
               first >= 0 ? (first/2)/8 : -1, bad, 2*n, bad ? "**FAIL**" : "OK");
    }
    return 0;
}
'''.replace("__NS__", ns)
open(r"E:\lc_boost\work\cmp_r8.cpp", "w", encoding="utf-8").write(prog)
put(c, r"E:\lc_boost\work\cmp_r8.cpp", f"{R}/src/cmp_r8.cpp")
rc, o, e = run(c, f"cd {R} && rm -f bin/cmp_r8 && {CXX} -o bin/cmp_r8 src/cmp_r8.cpp 2>&1 | grep error | head -4; ls bin/cmp_r8 2>/dev/null || echo NOBIN", timeout=600)
print(o.strip()[:300])
print(run(c, f"cd {R} && ./bin/cmp_r8", timeout=300)[1])
c.close()
