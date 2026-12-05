"""隔离测试: (1) split_bal17 数值保持性; (2) 向量化 pointwise_blk vs 原标量实现。"""
src = open(r"E:\lc_boost\work\v10.cpp", encoding="utf-8").read()
a = src.index("namespace fft {")
b = src.index("}  // namespace fft") + len("}  // namespace fft")
ns = src[a:b]

# split_bal17 在命名空间外, 提取
s0 = src.index("static size_t split_bal17")
s1 = src.index("// k=17: 64 个 digit")
split_fn = src[s0:s1]
m0 = src.index('#define DL2(t)')
m1 = src.index('#undef DL2') + len('#undef DL2')
merge_fn = src[m0:m1]

test = r'''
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
static constexpr int PAD = 128;
static constexpr int MAXC = 100010;
alignas(64) static u64 A[MAXC + 8];
alignas(64) static double FB[1u << 20], GB[1u << 20];

__SPLIT__
__NS__

// 原标量 pointwise_blk (从 v4 抄, 作为参照)
static void pointwise_blk_ref(__m128d* F, __m128d* G, u32 n, double nf) {
    using cpx = __m128d;
    const double sf = nf * 0.25;
    F[0] = _mm_mul_pd(_mm_fmadd_pd(_mm_unpacklo_pd(F[0], F[0]), G[0],
                                   _mm_mul_pd(_mm_unpackhi_pd(F[0], F[0]), _mm_permute_pd(G[0], 1))), _mm_set1_pd(nf));
    F[1] = _mm_mul_pd(_mm_fmaddsub_pd(_mm_unpacklo_pd(F[1], F[1]), G[1],
                                      _mm_mul_pd(_mm_unpackhi_pd(F[1], F[1]), _mm_permute_pd(G[1], 1))), _mm_set1_pd(nf));
    const cpx cjm = _mm_castsi128_pd(_mm_set_epi64x((int64_t)(1ull << 63), 0));
    const cpx ngm = _mm_castsi128_pd(_mm_set_epi64x((int64_t)(1ull << 63), (int64_t)(1ull << 63)));
    for (u32 bs = 2, be = 3; bs != n; bs <<= 1, be <<= 1) {
        for (u32 f = bs, b = f + bs - 1; f != be; ++f, --b) {
            cpx Fc = _mm_xor_pd(F[b], cjm), Gc = _mm_xor_pd(G[b], cjm);
            cpx fe = _mm_add_pd(F[f], Fc), fo = _mm_sub_pd(F[f], Fc);
            cpx ge = _mm_add_pd(G[f], Gc), go = _mm_sub_pd(G[f], Gc);
            cpx t = (f & 1) ? _mm_xor_pd(fft::twg(f >> 1), ngm) : fft::twg(f >> 1);
            cpx pa = _mm_sub_pd(fft::cmul(fe, ge), fft::cmul(fft::cmul(fo, go), t));
            cpx pb = _mm_add_pd(fft::cmul(ge, fo), fft::cmul(fe, go));
            F[f] = fft::cscale(_mm_add_pd(pa, pb), sf);
            F[b] = _mm_xor_pd(fft::cscale(_mm_sub_pd(pa, pb), sf), cjm);
        }
    }
}

int main() {
    // ---- test 1: split_bal17 数值保持 (多 n) ----
    {
    {
        static u64 B2[2] = {0x0123456789ABCDEFull, 0xFEDCBA9876543210ull};
        size_t t2 = split_bal17(B2, FB, 2, 1u << 20);
        printf("tiny: total=%zu digits=", t2);
        for (size_t q = 0; q < t2; ++q) printf("%.0f ", FB[q]);
        printf("\n");
    }
    for (size_t n : {40u, 701u, 468u, 1000u, 5000u, 20000u}) {

    u64 s = 88172645463325252ull;
    for (size_t i = 0; i < n; ++i) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; A[i] = s; }
    const size_t total = split_bal17(A, FB, n, 1u << 20);
    // 用 u128 逐 limb 重建: value = sum g[j] * 2^(17j), 再按 64 bit 取出比较
    u128 acc = 0; int nb = 0; size_t j = 0; int bad = 0;
    for (size_t i = 0; i < n; ++i) {
        while (nb < 64) {
            double vv = FB[j]; ++j; __int128 d = (__int128)(long long)(vv + (vv >= 0 ? 0.5 : -0.5));
            acc += (u128)((u64)(long long)d & 0x1FFFFull) << nb;   // 17-bit 模运算 (负数靠借位自然传播)
            nb += 17;
        }
        if ((u64)acc != A[i]) { if (bad < 3) printf("  limb %zu: got %016llx want %016llx\n", i, (unsigned long long)(u64)acc, (unsigned long long)A[i]); ++bad; }
        acc >>= 64; nb -= 64;
    }
    printf("test1 split_bal17 n=%-6zu: %s (%d bad, total digits=%zu)\n", n, bad ? "**FAIL**" : "OK", bad, total);
    }

    // ---- test 3: merge17 往返 (标准 17-bit digit -> limb) ----
    for (size_t nn : {17u, 34u, 40u}) {
        static u64 X[64], Y[64];
        for (size_t i = 0; i < nn; ++i) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; X[i] = s; }
        const size_t tot = ((nn << 6) + 16) / 17;
        static double D[512];
        for (size_t q = 0; q < tot; ++q) {           // 独立实现: 标准 17-bit digit
            size_t b = q * 17, li = b >> 6; u32 sh = (u32)(b & 63);
            u64 w = X[li] >> sh;
            if (sh && li + 1 < nn) w |= X[li + 1] << (64 - sh);
            D[q] = (double)(w & 0x1FFFF);
        }
        for (size_t i = 0; i < nn; ++i) Y[i] = 0;
        merge17(Y, D, nn);
        int bad3 = 0;
        for (size_t i = 0; i < nn; ++i) if (X[i] != Y[i]) ++bad3;
        printf("test3 merge17 n=%zu: %s (%d bad)\n", nn, bad3 ? "**FAIL**" : "OK", bad3);
    }

    // ---- test 2: pointwise_blk 向量化 vs 标量 ----
    for (u32 m : {64u, 1024u, 65536u}) {
        for (u32 i = 0; i < 2 * m; ++i) {
            s ^= s << 13; s ^= s >> 7; s ^= s << 17;
            FB[i] = (double)(s & 16383u) - 8192.0;
            GB[i] = (double)((s >> 20) & 16383u) - 8192.0;
        }
        static double C1[1u << 21];
        memcpy(C1, FB, 2 * m * 8);
        double nf = 1.0 / (3.0 * (double)m);
        fft::resize(m);
        fft::pointwise_blk((__m128d*)FB, (__m128d*)GB, m, nf);
        pointwise_blk_ref((__m128d*)C1, (__m128d*)GB, m, nf);
        double worst = 0;
        for (u32 i = 0; i < 2 * m; ++i) worst = fmax(worst, fabs(FB[i] - C1[i]));
        printf("test2 pointwise_blk m=%-6u max_abs_diff=%.3e  %s\n", m, worst, worst < 1e-9 ? "OK" : "**FAIL**");
    }
    return 0;
}
'''.replace("__SPLIT__", split_fn + "\n" + merge_fn).replace("__NS__", ns)
test = test.replace("__NS__", ns)
open(r"E:\lc_boost\work\iso_test.cpp", "w", encoding="utf-8").write(test)
print("wrote iso_test.cpp")
