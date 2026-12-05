"""v3f: 最终 split_b2 = k==14 用 128-bit 窗口一次出 4 digit, 其余长度回退 gather; 干净结构。"""
src = open(r"E:\lc_boost\work\v3d.cpp", encoding="utf-8").read()
src = src.replace("#define PF_STREAMS 4", "#define PF_STREAMS 2", 1)

start = src.index("static size_t split_b2(const u64* src, double* g, size_t n, int k, size_t zlim) {")
end = src.index("// k=14: 32 个 digit")
new = r'''// 位提取: 每 k 位一个 digit。
//  - k==14: 4 个 digit 共 56 bit, 一次 128-bit 窗口右移 (shrd) 就能全部取出,
//    不需要 vpgatherdd (Zen3 上 gather 是微码, 实测占 8.4% cycles 却只有 1.4% 指令)。
//  - 其它 k: 保留原 AVX2 gather 路径。
static size_t split_b2(const u64* src, double* g, size_t n, int k, size_t zlim) {
    const size_t total = ((n << 6) + (size_t)k - 1) / (size_t)k;
    const u32 m = (1u << k) - 1;
    size_t j = 0;
    if (k == 14) {
        const size_t vend4 = (total > 4) ? total - 4 : 0;
        for (; j < vend4; j += 4) {
            const size_t b = j * 14, li = b >> 6;
            const u32 sh = (u32)(b & 63);
            const u64 w0 = src[li], w1 = (li + 1 < n) ? src[li + 1] : 0;
            const u64 lo = (u64)((((u128)w1 << 64) | w0) >> sh);
            g[j + 0] = (double)(u32)(lo & m);
            g[j + 1] = (double)(u32)((lo >> 14) & m);
            g[j + 2] = (double)(u32)((lo >> 28) & m);
            g[j + 3] = (double)(u32)((lo >> 42) & m);
        }
    } else {
        const unsigned char* base = (const unsigned char*)src;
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
    }
    for (; j < total; ++j) {  // 安全标量尾 (末尾高位补 0)
        const size_t b = j * (size_t)k;
        const size_t li = b >> 6;
        const int sh = (int)(b & 63);
        u64 v = (li < n) ? (src[li] >> sh) : 0;
        if (sh && li + 1 < n) v |= src[li + 1] << (64 - sh);
        g[j] = (double)(u32)(v & m);
    }
    if (zlim > total) std::memset(g + total, 0, (zlim - total) * 8);
    return total;
}

'''
src = src[:start] + new + src[end:]
open(r"E:\lc_boost\work\v3f.cpp", "w", encoding="utf-8").write(src)
print("wrote v3f.cpp")
