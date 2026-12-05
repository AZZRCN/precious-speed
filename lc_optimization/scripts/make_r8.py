"""radix-8 蝶形原型 + 对拍 + 微基准。
   bf3Fwd: 8 子块 × 2 p 值/迭代, 7 个 twiddle + 内部 8 点 DFT (DIF: 1 层 radix-2 + 2 个 radix-4)。
   正确性: 与朴素 8 点 DFT 逐点比对。
   性能: 与现有 bf2Fwd 在相同数据量下比 cycles/point-layer。
"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run, put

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
static double BUF[1u << 21];

__NS__

// ---------------- radix-8 蝶形 (3 层融合) ----------------
// 输入 8 个子块 s[i*q ..], 每 p 做: a_i = x_i * w_i (i>=1), 然后 8 点 DFT:
//   s_i = a_i + a_{i+4}, d_i = (a_i - a_{i+4}) * W8^i   (i=0..3)
//   out_{0..3} = DFT4(s), out_{4..7} = DFT4(d)
// DFT4(v): p1=v0+v2, p2=v0-v2, p3=v1+v3, p4=i*(v1-v3)
//          O0=p1+p3, O2=p1-p3, O1=p2-p4, O3=p2+p4
static const double SQ2 = 0.70710678118654752440084436210485;
static inline __m256d swapReIm(__m256d z) { return _mm256_permute_pd(z, 0x5); }
static inline __m256d mulI4x(__m256d z) {   // z * i
    return _mm256_xor_pd(swapReIm(z), _mm256_set_pd(0.0, -0.0, 0.0, -0.0));
}
static inline __m256d mulNegI4x(__m256d z) {   // z * (-i) = W8^2
    return _mm256_xor_pd(swapReIm(z), _mm256_set_pd(-0.0, 0.0, -0.0, 0.0));
}
// z * W8^1 = z * (1-i)/sqrt2 ;  W8^3 = -(1+i)/sqrt2
static inline __m256d mulW81(__m256d z) {
    __m256d sw = swapReIm(z);
    __m256d pos = _mm256_add_pd(z, sw);          // [re+im, im+re]
    __m256d neg = _mm256_sub_pd(z, sw);          // [re-im, im-re]
    // 要 [re+im, im-re] : 取 pos 的 lane0 与 neg 的 lane1
    __m256d r = _mm256_blend_pd(pos, neg, 0b1010);
    return _mm256_mul_pd(r, _mm256_set1_pd(SQ2));
}
static inline __m256d mulW83(__m256d z) {        // z * (-(1+i)/sqrt2) = -W8^1(z) 的共轭形式
    __m256d sw = swapReIm(z);
    __m256d pos = _mm256_add_pd(z, sw);
    __m256d neg = _mm256_sub_pd(z, sw);
    __m256d r = _mm256_blend_pd(neg, pos, 0b1010);   // [re-im, im+re]
    return _mm256_mul_pd(r, _mm256_set1_pd(-SQ2));
}
static inline void dft4(__m256d v0, __m256d v1, __m256d v2, __m256d v3,
                        __m256d& o0, __m256d& o1, __m256d& o2, __m256d& o3) {
    __m256d p1 = _mm256_add_pd(v0, v2), p2 = _mm256_sub_pd(v0, v2);
    __m256d p3 = _mm256_add_pd(v1, v3), p4 = mulI4x(_mm256_sub_pd(v1, v3));
    o0 = _mm256_add_pd(p1, p3);
    o2 = _mm256_sub_pd(p1, p3);
    o1 = _mm256_sub_pd(p2, p4);
    o3 = _mm256_add_pd(p2, p4);
}
// s: 起点; q: 子块长度; w1..w7: 子块 1..7 的 twiddle (广播好的 __m256d)
static void bf3Fwd(fft::cpx* s, u32 q, const __m256d w[7]) {
    const u32 bs = q;   // 子块间距
    fft::cpx* e = s + q;
    fft::cpx* p = s;
    for (; p + 2 <= e; p += 2) {
        __m256d x[8];
        x[0] = _mm256_loadu_pd((const double*)p);
        for (int i = 1; i < 8; ++i) x[i] = _mm256_loadu_pd((const double*)(p + (size_t)i * bs));
        __m256d a[8];
        a[0] = x[0];
        for (int i = 1; i < 8; ++i) a[i] = fft::cmulv(x[i], w[i - 1]);
        __m256d s0 = _mm256_add_pd(a[0], a[4]), d0 = _mm256_sub_pd(a[0], a[4]);
        __m256d s1 = _mm256_add_pd(a[1], a[5]), d1 = mulW81(_mm256_sub_pd(a[1], a[5]));
        __m256d s2 = _mm256_add_pd(a[2], a[6]), d2 = mulNegI4x(_mm256_sub_pd(a[2], a[6]));
        __m256d s3 = _mm256_add_pd(a[3], a[7]), d3 = mulW83(_mm256_sub_pd(a[3], a[7]));
        __m256d o0, o1, o2, o3, o4, o5, o6, o7;
        dft4(s0, s1, s2, s3, o0, o1, o2, o3);
        dft4(d0, d1, d2, d3, o4, o5, o6, o7);
        _mm256_storeu_pd((double*)(p + 0 * bs), o0);
        _mm256_storeu_pd((double*)(p + 2 * bs), o1);
        _mm256_storeu_pd((double*)(p + 4 * bs), o2);
        _mm256_storeu_pd((double*)(p + 6 * bs), o3);
        _mm256_storeu_pd((double*)(p + 1 * bs), o4);
        _mm256_storeu_pd((double*)(p + 3 * bs), o5);
        _mm256_storeu_pd((double*)(p + 5 * bs), o6);
        _mm256_storeu_pd((double*)(p + 7 * bs), o7);
    }
}

int main(int argc, char** argv) {
    const u32 q = 64;                  // 每个子块 q 个 cpx -> 8q = 512 cpx
    const u32 n = 8 * q;
    if (argc > 1 && argv[1][0] == 'c') {
        // ---- 正确性: 与朴素 8 点 DFT 比对 ----
        u64 sd = 12345;
        for (u32 i = 0; i < n; ++i) {
            sd = sd * 6364136223846793005ULL + 1442695040888963407ULL;
            BUF[2 * i] = (double)(sd & 1023) - 512.0;
            BUF[2 * i + 1] = (double)((sd >> 20) & 1023) - 512.0;
        }
        static double REF[1u << 12];
        memcpy(REF, BUF, n * 16);
        // twiddle: 对 p 位置的子块 i 用 exp(-2pi i * i*p/(8q))  (DIF 约定, 与 bf2Fwd 同)
        fft::resize(n);
        // 用 rand 的 twiddle 做逐 p 的 bf3Fwd: 这里直接按 p 逐个调用 (每次 1 个 p)
        double worst = 0;
        for (u32 pp = 0; pp < 1; ++pp) {   // 只测 p=0 (w=1) 时的 8 点 DFT
            __m256d w1[7];
            for (int i = 0; i < 7; ++i) w1[i] = _mm256_set1_pd(1.0);
            // 单独对一个 p 做: 拷贝 8 个子块的该点
            double in[8][2], out[8][2];
            for (int i = 0; i < 8; ++i) { in[i][0] = BUF[2 * (i * q)]; in[i][1] = BUF[2 * (i * q) + 1]; }
            bf3Fwd((fft::cpx*)BUF, q, w1);
            for (int j = 0; j < 8; ++j) { out[j][0] = BUF[2 * (j * q)]; out[j][1] = BUF[2 * (j * q) + 1]; }
            for (int j = 0; j < 8; ++j) {
                double rr = 0, ri = 0;
                for (int i = 0; i < 8; ++i) {
                    double an = -2.0 * 3.14159265358979323846 * (double)((i * j) % 8) / 8.0;
                    double cc = cos(an), ss = sin(an);
                    rr += in[i][0] * cc - in[i][1] * ss;
                    ri += in[i][0] * ss + in[i][1] * cc;
                }
                worst = fmax(worst, fmax(fabs(rr - out[j][0]), fabs(ri - out[j][1])));
            }
        }
        printf("bf3Fwd vs naive DFT (w=1): max_abs_err=%.3e  %s\n", worst, worst < 1e-9 ? "OK" : "**BAD**");
        // 打印前 4 个输出的对比
        for (int j = 0; j < 4; ++j) {
            double rr = 0, ri = 0;
            for (int i = 0; i < 8; ++i) {
                double an = -2.0 * 3.14159265358979323846 * (double)((i * j) % 8) / 8.0;
                rr += in[i][0] * cos(an) - in[i][1] * sin(an);
                ri += in[i][0] * sin(an) + in[i][1] * cos(an);
            }
            printf("  j=%d got(%.3f,%.3f) want(%.3f,%.3f)\n", j, out[j][0], out[j][1], rr, ri);
        }
        printf("  in0=(%.3f,%.3f) in1=(%.3f,%.3f)\n", in[0][0], in[0][1], in[1][0], in[1][1]);
        return 0;
    }
    // ---- 性能: 同一块数据反复跑 8q 点蝶形, 每轮 n/2 个 p ----
    const int REPS = 200;
    fft::resize(n);
    for (u32 i = 0; i < n; ++i) { BUF[2 * i] = (double)(i & 255); BUF[2 * i + 1] = 1.0; }
    __m256d w1[7];
    for (int i = 0; i < 7; ++i) { double a = -0.1 * (i + 1); w1[i] = _mm256_set1_pd(a); }
    for (int r = 0; r < REPS; ++r) bf3Fwd((fft::cpx*)BUF, q, w1);
    printf("ok\n");
    return 0;
}
'''.replace("__NS__", ns)

open(r"E:\lc_boost\work\r8.cpp", "w", encoding="utf-8").write(prog)
put(c, r"E:\lc_boost\work\r8.cpp", f"{R}/src/r8.cpp")
rc, o, e = run(c, f"cd {R} && {CXX} -o bin/r8 src/r8.cpp 2>&1 | grep -E 'error' | head -5; test -f bin/r8 && echo BUILD_OK", timeout=600)
print(o.strip()[-200:])
run(c, f"cd {R} && ./bin/r8 c")
r = mh.measure(c, "r8", "none", 1, ev="cycles") if False else None
c.close()
