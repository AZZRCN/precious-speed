# -*- coding: utf-8 -*-
"""v13: AVX2 parseLimbs (32 decimal digits -> 8 limbs per iteration)."""
src = open(r"E:\lc_boost\work\adddec_v10.cpp", encoding="latin-1").read()
old = """    static int parseLimbs(const char *s, int len, uint32_t *out) {
        const char *end = s + len;
        int n = 0;
        __m128i k0 = _mm_set1_epi8('0');
        __m128i k01 = _mm_set1_epi16(0x010A);
        __m128i k100 = _mm_set1_epi32(0x00010064);
        while (end - s >= 16) {"""
assert old in src, "parseLimbs head"
new = """    static int parseLimbs(const char *s, int len, uint32_t *out) {
        const char *end = s + len;
        int n = 0;
        __m128i k0 = _mm_set1_epi8('0');
        __m128i k01 = _mm_set1_epi16(0x010A);
        __m128i k100 = _mm_set1_epi32(0x00010064);
        {
            const __m256i K0 = _mm256_set1_epi8('0');
            const __m256i K01 = _mm256_set1_epi16(0x010A);
            const __m256i K100 = _mm256_set1_epi32(0x00010064);
            while (end - s >= 32) {
                end -= 32;
                __m256i d = _mm256_sub_epi8(_mm256_loadu_si256((const __m256i *)end), K0);
                __m256i t1 = _mm256_maddubs_epi16(d, K01);      // 16 x 2-digit
                __m256i t2 = _mm256_madd_epi16(t1, K100);       // 8 x 4-digit (lane0 = high)
                t2 = _mm256_shuffle_epi32(t2, 0x1B);            // LS-first within each lane
                t2 = _mm256_permute2x128_si256(t2, t2, 0x01);   // swap lanes -> LS-first overall
                _mm256_storeu_si256((__m256i *)(out + n), t2);
                n += 8;
            }
        }
        while (end - s >= 16) {"""
src = src.replace(old, new, 1)
open(r"E:\lc_boost\work\adddec_v13.cpp", "w", encoding="latin-1").write(src)
print("v13 written")
