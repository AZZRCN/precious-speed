import re
base = open(r"E:\lc_boost\work\addhex_v32.cpp", encoding="utf-8").read()

# ---- v33: carry without extra add (use v < a, valid only when same sign)
s = base.replace(
    """        uint64_t s = a + b;
        carry = (sa == sb) & (s < a);""",
    """        carry = (sa == sb) & (v < a);""")
assert s != base and "uint64_t s = a + b;" not in s
open(r"E:\lc_boost\work\addhex_v33.cpp", "w", encoding="utf-8").write(s)

# ---- v34: no input prefetch
s = base.replace("        __builtin_prefetch(p + PF_DIST, 0, 0);\n", "")
assert s != base
open(r"E:\lc_boost\work\addhex_v34.cpp", "w", encoding="utf-8").write(s)

# ---- v35: scalar branchless add/sub instead of SIMD 3-candidate
old = """    {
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
new = """    {
        uint64_t s = a + b;
        uint64_t ds = a - b;
        uint64_t m = (uint64_t)((int64_t)ds >> 63);      // all ones iff a < b
        uint64_t mag = (ds ^ m) - m;                     // |a - b|
        uint64_t dm = (uint64_t)-(int64_t)(sa != sb);    // all ones iff signs differ
        v = s + ((mag - s) & dm);
        sign = sa ^ ((int)(sa != sb) & (int)(m & 1));
        carry = (sa == sb) & (v < a);
    }"""
assert old in base
s = base.replace(old, new)
open(r"E:\lc_boost\work\addhex_v35.cpp", "w", encoding="utf-8").write(s)

# ---- v36: prefetch distance 256
s = base.replace("#define PF_DIST 512", "#define PF_DIST 256")
open(r"E:\lc_boost\work\addhex_v36.cpp", "w", encoding="utf-8").write(s)
print("ok")
