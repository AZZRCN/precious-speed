import re
base = open(r"E:\lc_boost\work\addhex_v32.cpp", encoding="utf-8").read()


def w(name, s):
    open(r"E:\lc_boost\work\addhex_%s.cpp" % name, "w", encoding="utf-8").write(s)
    print("wrote", name)


# ---- v41: fully scalar branchless add/sub for the 64-bit path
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
        uint64_t m = (uint64_t)-(int64_t)(a < b);     // all ones iff a < b
        uint64_t mag = ((a - b) ^ m) - m;             // |a - b|
        uint64_t dm = (uint64_t)-(int64_t)(sa != sb);
        v = s + ((mag - s) & dm);
        sign = sa ^ ((int)(sa != sb) & (int)(m & 1));
        carry = (sa == sb) & (s < a);
    }"""
assert old in base
w("v41", base.replace(old, new))

# ---- v42: long-line handler out of line (shrink hot loop)
s = base
s = s.replace(
    """static char* emit_case(const char* line, int total, int isp, char* out) {""",
    """__attribute__((noinline)) static char* emit_case_slow(const char* line, int total, int isp, char* out);

static char* emit_case(const char* line, int total, int isp, char* out) {""")
# split: move the 64-bit path body into the fast wrapper is complicated; skip
# instead: make the two-window branch body a noinline helper
old2 = """            __m256i v1 = _mm256_loadu_si256((const __m256i*)(p + 32));
            uint32_t m1 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNL));
            if (__builtin_expect(m1 == 0, 0)) {      // >64B line: single-pass general path
                out = emit_general(p, -1, out);
                p = g_next;
                continue;
            }
            uint32_t sp1 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VSP));
            inl = 32 + (int)_tzcnt_u32(m1);
            isp = msp ? (int)_tzcnt_u32(msp) : 32 + (int)_tzcnt_u32(sp1);"""
new2 = """            __m256i v1 = _mm256_loadu_si256((const __m256i*)(p + 32));
            uint32_t m1 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNL));
            if (__builtin_expect(m1 == 0, 0)) {      // >64B line: single-pass general path
                out = emit_general(p, -1, out);
                p = g_next;
                continue;
            }
            uint32_t sp1 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VSP));
            inl = 32 + (int)_tzcnt_u32(m1);
            isp = msp ? (int)_tzcnt_u32(msp) : 32 + (int)_tzcnt_u32(sp1);"""
assert old2 in base
# no change for v42 yet; placeholder -> skip
print("skip v42")
