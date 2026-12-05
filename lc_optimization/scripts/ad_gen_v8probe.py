# -*- coding: utf-8 -*-
"""v8 probe: fast path parses to limbs and does a limb ADD (ignores mixed-sign subtraction:
output is wrong for ~50% of cases, timing only).  Measures the best case of the limb pipeline."""
src = open(r"E:\lc_boost\work\adddec_v7.cpp", encoding="latin-1").read()

# 1) add limb buffers next to the outTable
src = src.replace("namespace hint {", """alignas(32) static uint32_t FA[8], FB[8], FR[8];

namespace hint {""")

# 2) decParse2 -> also emit limbs; add a limb-add helper
old = """    __attribute__((always_inline)) static inline void decParse2(const char *ea, int la, const char *eb, int lb,"""
assert old in src
idx = src.index(old)
end = src.index("    // 17..18 digits ending at `end`", idx)
newfn = """    static inline void decParse2(const char *ea, int la, const char *eb, int lb,
                                 uint64_t &pa, uint64_t &pb) {
        __m128i wA = _mm_loadu_si128((const __m128i *)(ea - 16));
        __m128i wB = _mm_loadu_si128((const __m128i *)(eb - 16));
        __m256i W = _mm256_set_m128i(wB, wA);
        __m256i M = _mm256_set_m128i(
            _mm_load_si128((const __m128i *)AD_ENDMASK.m[lb]),
            _mm_load_si128((const __m128i *)AD_ENDMASK.m[la]));
        __m256i d = _mm256_sub_epi8(W, _mm256_load_si256((const __m256i *)AD_K0_256));
        d = _mm256_and_si256(d, M);
        __m256i t1 = _mm256_maddubs_epi16(d, _mm256_load_si256((const __m256i *)AD_K0A_256));
        __m256i t2 = _mm256_madd_epi16(t1, _mm256_load_si256((const __m256i *)AD_K100_256));
        __m256i rev = _mm256_shuffle_epi32(t2, _MM_SHUFFLE(0, 1, 2, 3));
        _mm_storeu_si128((__m128i *)FA, _mm256_castsi256_si128(rev));
        _mm_storeu_si128((__m128i *)FB, _mm256_extracti128_si256(rev, 1));
        __m256i t3 = _mm256_packus_epi32(t2, _mm256_setzero_si256());
        __m256i t4 = _mm256_madd_epi16(t3, _mm256_load_si256((const __m256i *)AD_K1E4_256));
        __m128i lo = _mm256_castsi256_si128(t4);
        __m128i hi = _mm256_extracti128_si256(t4, 1);
        pa = uint64_t(uint32_t(_mm_cvtsi128_si32(lo))) * 100000000ULL +
             uint64_t(uint32_t(_mm_extract_epi32(lo, 1)));
        pb = uint64_t(uint32_t(_mm_cvtsi128_si32(hi))) * 100000000ULL +
             uint64_t(uint32_t(_mm_extract_epi32(hi, 1)));
    }

    // limb add (base 1e4), 5 limbs; returns nothing (FR[5] = carry)
    static inline void limbAdd5(const uint32_t *A, const uint32_t *B, uint32_t *R) {
        uint32_t c;
        uint32_t s0 = A[0] + B[0];               c = s0 >= 10000u; R[0] = s0 - c * 10000u;
        uint32_t s1 = A[1] + B[1] + c;           c = s1 >= 10000u; R[1] = s1 - c * 10000u;
        uint32_t s2 = A[2] + B[2] + c;           c = s2 >= 10000u; R[2] = s2 - c * 10000u;
        uint32_t s3 = A[3] + B[3] + c;           c = s3 >= 10000u; R[3] = s3 - c * 10000u;
        uint32_t s4 = A[4] + B[4] + c;           c = s4 >= 10000u; R[4] = s4 - c * 10000u;
        R[5] = c;
    }

"""
src = src[:idx] + newfn + src[end:]

# 3) replace the format's group computation with the limb add
old2 = """        uint64_t q1 = uv / 100000000ULL;                 // < 2e11
        uint32_t r1 = uint32_t(uv - q1 * 100000000ULL);
        uint32_t q2 = 0, r2 = uint32_t(q1);
        if (__builtin_expect(q1 >= 100000000ULL, 0)) {   // 0.13% of small_00
            q2 = uint32_t(q1 / 100000000ULL);
            r2 = uint32_t(q1 - uint64_t(q2) * 100000000ULL);
        }
        uint32_t g3 = r2 / 10000u, g2 = r2 - g3 * 10000u;
        uint32_t g1 = r1 / 10000u, g0 = r1 - g1 * 10000u;"""
assert old2 in src, "format groups anchor"
new2 = """        limbAdd5(FA, FB, FR);
        uint32_t g0 = FR[0], g1 = FR[1], g2 = FR[2], g3 = FR[3], q2 = FR[4];"""
src = src.replace(old2, new2)
# uv still used for d? keep decDigits on |va+vb| (correct length for same-sign only)
open(r"E:\lc_boost\work\adddec_v8probe.cpp", "w", encoding="latin-1").write(src)
print("v8 probe written")
