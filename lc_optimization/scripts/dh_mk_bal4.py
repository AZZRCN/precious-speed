import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, R

SRC = open(r"D:\lc_bench\dh_h51.cpp", encoding="utf-8").read()

NEW = r'''static size_t split_bal(const u64* src, double* g, size_t n, int k, size_t zlim) {
    const size_t total = ((n << 6) + (size_t)k - 1) / (size_t)k;
    const unsigned char* base = (const unsigned char*)src;
    const u32 m = (1u << k) - 1;
    size_t j = 0;
    int bprev = 0;
    // j=0: b_{-1} 不存在 (bit -1), 单独标量处理
    {
        u64 v = (n > 0) ? src[0] : 0;
        const u32 dd = (u32)(v & m);
        const int bj = (int)(dd >> (k - 1)) & 1;
        g[0] = (double)((int)dd - (bj << k));
        bprev = bj;
        j = 1;
    }
    // 向量段: 每个 lane 抓 k+1 bit 窗口, 起点 = j*k - 1 => bit0 = b_{j-1}, bit1..k = d_j。
    // 这样 b_{j-1} 直接从内存拿到, 不需要跨 lane / 跨迭代的进位链 (去掉了串行依赖)。
    size_t vend = ((n << 6) >= 32) ? ((n << 6) - 32) / (size_t)k : 0;
    if (vend > total) vend = total;
    if (vend > 1) vend = 1 + ((vend - 1) & ~(size_t)7);
    if (vend > 1) {
        const __m256i off0 = _mm256_setr_epi32(k - 1, 2 * k - 1, 3 * k - 1, 4 * k - 1,
                                               5 * k - 1, 6 * k - 1, 7 * k - 1, 8 * k - 1);
        const __m256i step = _mm256_set1_epi32(8 * k);
        const __m256i mv = _mm256_set1_epi32((int)((1u << (k + 1)) - 1));
        const __m256i m7 = _mm256_set1_epi32(7);
        const __m256i one = _mm256_set1_epi32(1);
        __m256i bit = off0;
        for (; j < vend; j += 8) {
            __m256i bo = _mm256_srli_epi32(bit, 3);
            __m256i sh = _mm256_and_si256(bit, m7);
            __m256i w = _mm256_i32gather_epi32((const int*)base, bo, 1);
            __m256i win = _mm256_and_si256(_mm256_srlv_epi32(w, sh), mv);
            __m256i bp = _mm256_and_si256(win, one);                 // b_{j-1}
            __m256i d = _mm256_srli_epi32(win, 1);                   // d_j
            __m256i bj = _mm256_and_si256(_mm256_srli_epi32(win, k), one);   // b_j
            __m256i x = _mm256_sub_epi32(_mm256_add_epi32(d, bp), _mm256_slli_epi32(bj, k));
            _mm256_storeu_pd(g + j, _mm256_cvtepi32_pd(_mm256_castsi256_si128(x)));
            _mm256_storeu_pd(g + j + 4, _mm256_cvtepi32_pd(_mm256_extracti128_si256(x, 1)));
            bprev = _mm256_extract_epi32(bj, 7);
            bit = _mm256_add_epi32(bit, step);
        }
    }
    for (; j < total; ++j) {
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
    size_t pieces;
    if (zlim > total) { g[total] = (double)bprev; pieces = total + 1; }
    else { if (bprev) g[total - 1] += (double)((u32)1 << k); pieces = total; }
    if (zlim > pieces) std::memset(g + pieces, 0, (zlim - pieces) * 8);
    return pieces;
}'''

i = SRC.index("static size_t split_bal(const u64* src")
j = SRC.index("    return pieces;\n}", i) + len("    return pieces;\n}")
OUT = SRC[:i] + NEW + SRC[j:]
assert OUT.count("static size_t split_bal(") == 1

if __name__ == "__main__":
    open(r"D:\lc_bench\dh_h51b.cpp", "w", encoding="utf-8").write(OUT)
    c = connect()
    print("build", build(c, OUT, "dh_h51b"))
    rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
    cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in') and 'adv' not in l)
    bad = check(c, "dh_h51b", cases)
    print(f"dh_h51b: {len(cases)-len(bad)}/{len(cases)} AC bad={bad}", flush=True)
    c.close()
