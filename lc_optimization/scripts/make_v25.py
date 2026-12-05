import sys
src = open(r"E:\lc_boost\work\addhex_v22.cpp", encoding="utf-8").read()

old = """    uint64_t v;
    int sign;
    bool carry = false;
    if (sa == sb) {
        v = a + b;
        carry = (v < a);
        sign = sa;
    } else if (a >= b) {
        v = a - b;
        sign = sa;
    } else {
        v = b - a;
        sign = sb;
    }"""
new = """    uint64_t v;
    int sign;
    bool carry = false;
    {
        // branchless: three candidate results computed in SIMD, selected by masks
        __m128i A = _mm_cvtsi64_si128((long long)a);
        __m128i B = _mm_cvtsi64_si128((long long)b);
        __m128i S = _mm_add_epi64(A, B);
        __m128i D1 = _mm_sub_epi64(A, B);
        __m128i D2 = _mm_sub_epi64(B, A);
        __m128i bias = _mm_set1_epi64x((long long)0x8000000000000000ULL);
        __m128i ge = _mm_cmpgt_epi64(_mm_xor_si128(A, bias), _mm_xor_si128(B, bias));
        __m128i gq = _mm_or_si128(ge, _mm_cmpeq_epi64(A, B));
        __m128i mag = _mm_blendv_epi8(D2, D1, gq);
        __m128i dm = _mm_set1_epi64x((long long)(-(int64_t)(sa != sb)));
        v = (uint64_t)_mm_cvtsi128_si64(_mm_blendv_epi8(S, mag, dm));
        int gqb = _mm_movemask_epi8(gq) & 1;
        sign = sa ^ ((sa != sb) & (gqb ^ 1));
        uint64_t s = a + b;
        carry = (sa == sb) & (s < a);
    }"""
assert old in src
src = src.replace(old, new)
open(r"E:\lc_boost\work\addhex_v25.cpp","w",encoding="utf-8").write(src)
print("v25 written")
