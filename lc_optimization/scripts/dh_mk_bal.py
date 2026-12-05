import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, measure, show, R

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v3_safe.cpp", encoding="utf-8").read()   # CYCB=50, LL10


def rep(s, old, new, cnt=1):
    assert old in s, "NOTFOUND: " + old[:100]
    return s.replace(old, new, cnt)


def make(balanced=True, kscan=False, cycb=None, ll=None):
    s = BASE
    if ll is not None:
        s = rep(s, "#define FFT_LEAF_LOG 10", f"#define FFT_LEAF_LOG {ll}")
    if cycb is not None:
        s = rep(s, "g_cycbudget_log2 = e ? atoi(e) : 50;", f"g_cycbudget_log2 = e ? atoi(e) : {cycb};")
        s = rep(s, "static int  g_cycbudget_log2 = 50;", f"static int  g_cycbudget_log2 = {cycb};")

    if not balanced:
        if kscan:
            s = rep(s, """static inline int pick_k(size_t u) {
    static const size_t gk[11] = {19ull << 4,  18ull << 6,  17ull << 8, 16ull << 10,
                                  15ull << 12, 14ull << 14, 13ull << 16, 12ull << 18,
                                  11ull << 20, 10ull << 22, ~size_t(0)};
    int i = 0;
    while (u > gk[i]) ++i;
    return 19 - i;
}""", """static inline int pick_k(size_t u) {
    int bk = 10; u32 bl = 0xffffffffu;
    for (int k = 10; k <= 19; ++k) {
        u32 lm = fft_len_for(u, k);
        if (((size_t)lm << (2 * k)) > ((size_t)1 << 48)) continue;   // 线性精度预算 2^(2k)*lm <= 2^48
        if (lm < bl) { bl = lm; bk = k; }
    }
    return bk;
}""")
        return s

    # ---------- 1) i128 typedef ----------
    s = rep(s, "using u128 = __uint128_t;", "using u128 = __uint128_t;\nusing i128 = __int128;")

    # ---------- 2) fft_len_for: +2 (balanced 两个操作数各多一个最高 digit) ----------
    s = rep(s, """static inline u32 fft_len_for(size_t u, int k) {
    const u32 c = (u32)((u * 64 + (size_t)k - 1) / (size_t)k);
    return fft_ceil_tiers(c);
}""", """static inline u32 fft_len_for(size_t u, int k) {
    // v4-balanced: 每个操作数多一个最高 digit (x_total = b_{total-1}), 乘积项数 +2
    const u32 c = (u32)((u * 64 + (size_t)k - 1) / (size_t)k + 2);
    return fft_ceil_tiers(c);
}""")
    # FMT=0 归因路径同步
    s = rep(s, "const u32 coeffs = (u32)(F.u * 64 / F.k) + 1;", "const u32 coeffs = (u32)(F.u * 64 / F.k) + 2;")

    # ---------- 3) split_b2: balanced signed digits ----------
    s = rep(s, """    const u32 m = (1u << k) - 1;
    size_t j = 0;
    // 向量段: 保证 gather 读取的 4 字节完全落在 [0, 8n)
    size_t vend = ((n << 6) >= 32) ? ((n << 6) - 32) / (size_t)k : 0;
    if (vend > total) vend = total;
    vend &= ~(size_t)7;
    if (vend) {
        const __m256i off0 = _mm256_setr_epi32(0, k, 2 * k, 3 * k, 4 * k, 5 * k, 6 * k, 7 * k);
        const __m256i step = _mm256_set1_epi32(8 * k);
        const __m256i mv = _mm256_set1_epi32((int)m);
        const __m256i m7 = _mm256_set1_epi32(7);
        __m256i bit = off0;
        for (; j < vend; j += 8) {
            __m256i bo = _mm256_srli_epi32(bit, 3);
            __m256i sh = _mm256_and_si256(bit, m7);
            __m256i w = _mm256_i32gather_epi32((const int*)base, bo, 1);
            w = _mm256_and_si256(_mm256_srlv_epi32(w, sh), mv);
            _mm256_storeu_pd(g + j, _mm256_cvtepi32_pd(_mm256_castsi256_si128(w)));
            _mm256_storeu_pd(g + j + 4, _mm256_cvtepi32_pd(_mm256_extracti128_si256(w, 1)));
            bit = _mm256_add_epi32(bit, step);
        }
    }
    for (; j < total; ++j) {  // 安全标量尾 (末尾高位补 0)
        const size_t b = j * (size_t)k;
        const size_t li = b >> 6;
        const int sh = (int)(b & 63);
        u64 v = (li < n) ? (src[li] >> sh) : 0;
        if (sh && li + 1 < n) v |= src[li + 1] << (64 - sh);
        g[j] = (double)(u32)(v & m);
    }
    // 只清尾部: 前 total 项已被写满, 全量 memset 是冗余双写
    if (zlim > total) std::memset(g + total, 0, (zlim - total) * 8);
    return total;""",
    """    const u32 m = (1u << k) - 1;
    size_t j = 0;
    int bprev = 0;
    // 向量段: 保证 gather 读取的 4 字节完全落在 [0, 8n)
    size_t vend = ((n << 6) >= 32) ? ((n << 6) - 32) / (size_t)k : 0;
    if (vend > total) vend = total;
    vend &= ~(size_t)7;
    if (vend) {
        const __m256i off0 = _mm256_setr_epi32(0, k, 2 * k, 3 * k, 4 * k, 5 * k, 6 * k, 7 * k);
        const __m256i step = _mm256_set1_epi32(8 * k);
        const __m256i mv = _mm256_set1_epi32((int)m);
        const __m256i m7 = _mm256_set1_epi32(7);
        const __m256i halfm1 = _mm256_set1_epi32((int)((1u << (k - 1)) - 1));
        const __m256i one = _mm256_set1_epi32(1);
        const __m256i rot = _mm256_setr_epi32(7, 0, 1, 2, 3, 4, 5, 6);
        __m256i bit = off0;
        for (; j < vend; j += 8) {
            __m256i bo = _mm256_srli_epi32(bit, 3);
            __m256i sh = _mm256_and_si256(bit, m7);
            __m256i w = _mm256_i32gather_epi32((const int*)base, bo, 1);
            w = _mm256_and_si256(_mm256_srlv_epi32(w, sh), mv);
            // balanced: x_j = d_j + b_{j-1} - b_j*2^k, b_j = [d_j >= 2^(k-1)]  => |x_j| <= 2^(k-1)
            __m256i bb = _mm256_and_si256(_mm256_cmpgt_epi32(w, halfm1), one);
            __m256i bs = _mm256_permutevar8x32_epi32(bb, rot);                 // lane i = b_{j+i-1}
            bs = _mm256_blend_epi32(bs, _mm256_set1_epi32(bprev), 0x01);
            __m256i x = _mm256_sub_epi32(_mm256_add_epi32(w, bs), _mm256_slli_epi32(bb, k));
            _mm256_storeu_pd(g + j, _mm256_cvtepi32_pd(_mm256_castsi256_si128(x)));
            _mm256_storeu_pd(g + j + 4, _mm256_cvtepi32_pd(_mm256_extracti128_si256(x, 1)));
            bprev = _mm256_extract_epi32(bb, 7);
            bit = _mm256_add_epi32(bit, step);
        }
    }
    for (; j < total; ++j) {  // 安全标量尾 (末尾高位补 0)
        const size_t b = j * (size_t)k;
        const size_t li = b >> 6;
        const int sh = (int)(b & 63);
        u64 v = (li < n) ? (src[li] >> sh) : 0;
        if (sh && li + 1 < n) v |= src[li + 1] << (64 - sh);
        const u32 dd = (u32)(v & m);
        const int bj = (int)(dd >> (k - 1)) & 1;
        g[j] = (double)((int)dd + bprev - (bj << k));
        bprev = bj;
    }
    // 最高位的 balance 项 x_total = b_{total-1}; 若 zlim 不够则折叠回末位 (数学仍精确)
    size_t pieces;
    if (zlim > total) { g[total] = (double)bprev; pieces = total + 1; }
    else { if (bprev) g[total - 1] += (double)((u32)1 << k); pieces = total; }
    if (zlim > pieces) std::memset(g + pieces, 0, (zlim - pieces) * 8);
    return pieces;""")

    # ---------- 4) merge_b2: signed 128-bit accumulation ----------
    s = rep(s, """__attribute__((noinline)) static void merge_b2(u64* f, const double* g, size_t n, int k) {
    size_t i = 0, j = 0;
    int w = 0;
    u128 tmp = 0;
    while (i < n) {
        while (w < 64) { tmp += (u128)(u64)(int64_t)(g[j++] + 0.5) << w; w += k; }
        f[i++] = (u64)tmp;
        tmp >>= 64, w -= 64;
    }
}""",
    """static inline int64_t dhrnd(double v) { return (int64_t)(v + (v >= 0.0 ? 0.5 : -0.5)); }
__attribute__((noinline)) static void merge_b2(u64* f, const double* g, size_t n, int k) {
    size_t i = 0, j = 0;
    int w = 0;
    i128 tmp = 0;                       // v4: 有符号累加 (balanced digit 可为负)
    while (i < n) {
        while (w < 64) { tmp += (i128)dhrnd(g[j++]) << w; w += k; }
        f[i++] = (u64)tmp;
        tmp >>= 64, w -= 64;            // 算术右移 = floor, 余下高位仍精确
    }
}""")

    # ---------- 5) cyc_mul_fixed 的内联 merge: 有符号 ----------
    s = rep(s, """    u128 tmp = 0; int w = 0; size_t jj = 0;
    for (int limb = 0; limb < F.mc; ++limb) {
        while (w < 64) { tmp += (u128)(u64)(FB[jj] + 0.5) << w; w += F.k; ++jj; }
        out[limb] = (u64)tmp; tmp >>= 64; w -= 64;
    }
    if (tmp) {                                   // B^mc ≡ 1 回绕""",
    """    i128 tmp = 0; int w = 0; size_t jj = 0;
    for (int limb = 0; limb < F.mc; ++limb) {
        while (w < 64) { tmp += (i128)dhrnd(FB[jj]) << w; w += F.k; ++jj; }
        out[limb] = (u64)tmp; tmp >>= 64; w -= 64;
    }
    if (tmp) {                                   // B^mc ≡ 1 回绕""")
    s = rep(s, """    if (tmp) {                                   // B^mc ≡ 1 回绕
        u128 c = tmp;""", """    if (tmp) {                                   // B^mc ≡ 1 回绕
        u128 c = (u128)tmp;""")

    # ---------- 6) pick_cyclic: balanced 上界小 4 倍 ----------
    s = rep(s, "if (d > ((size_t)1 << g_cycbudget_log2) >> (2 * k)) continue;   // d*2^(2k) <= 2^CYCB",
            "if (d > ((size_t)1 << g_cycbudget_log2) >> (2 * k - 2)) continue;   // v4-balanced: d*2^(2k-2) <= 2^CYCB")

    # ---------- 7) pick_k: 可选的自适应扫描 (min lm under 2^(2k-2)*lm <= 2^48) ----------
    if kscan:
        s = rep(s, """static inline int pick_k(size_t u) {
    static const size_t gk[11] = {19ull << 4,  18ull << 6,  17ull << 8, 16ull << 10,
                                  15ull << 12, 14ull << 14, 13ull << 16, 12ull << 18,
                                  11ull << 20, 10ull << 22, ~size_t(0)};
    int i = 0;
    while (u > gk[i]) ++i;
    return 19 - i;
}""", """static inline int pick_k(size_t u) {
    int bk = 10; u32 bl = 0xffffffffu;
    for (int k = 10; k <= 19; ++k) {
        u32 lm = fft_len_for(u, k);
        if (((size_t)lm << (2 * k - 2)) > ((size_t)1 << 48)) continue;   // balanced: 2^(2k-2)*lm <= 2^48
        if (lm < bl) { bl = lm; bk = k; }
    }
    return bk;
}""")
    return s


if __name__ == "__main__":
    c = connect()
    variants = {
        "dh_b1": make(cycb=50),                 # balanced, 原 pick_k, CYCB 50
        "dh_b2": make(cycb=50, kscan=True),     # balanced + k 扫描
    }
    srcs = {}
    for name, s in variants.items():
        srcs[name] = s
        open(rf"D:\lc_bench\{name}.cpp", "w", encoding="utf-8").write(s)
        print(name, "build", build(c, s, name), flush=True)
    rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
    cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in') and 'adv' not in l)
    for name in variants:
        bad = check(c, name, cases)
        print(f"{name}: {len(cases)-len(bad)}/{len(cases)} AC bad={bad}", flush=True)
    c.close()
