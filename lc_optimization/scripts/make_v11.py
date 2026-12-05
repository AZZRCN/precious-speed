import re
src = open(r"E:\lc_boost\work\addhex_v10.cpp", encoding="utf-8").read()

CONST = r'''
struct V16 { alignas(16) uint8_t b[16]; };
struct V32 { alignas(32) uint8_t b[32]; };
template <int N, uint8_t X> struct Fill16 { V16 v{}; constexpr Fill16() { for (int i = 0; i < 16; ++i) v.b[i] = X; } };
template <int N, uint8_t X> struct Fill32 { V32 v{}; constexpr Fill32() { for (int i = 0; i < 32; ++i) v.b[i] = X; } };
alignas(16) static constexpr Fill16<0, 0xD0> K_D0{};   // -0x30
alignas(16) static constexpr Fill16<0, 0x09> K_09{};
alignas(16) static constexpr Fill16<0, 0x07> K_07{};
alignas(16) static constexpr Fill16<0, 0x0F> K_0F{};
alignas(32) static constexpr Fill32<0, 0xD0> K_D0_32{};
alignas(32) static constexpr Fill32<0, 0x09> K_09_32{};
alignas(32) static constexpr Fill32<0, 0x07> K_07_32{};
static inline __m128i L128(const V16& c) { return _mm_load_si128((const __m128i*)c.b); }
static inline __m256i L256(const V32& c) { return _mm256_load_si256((const __m256i*)c.b); }
'''
src = src.replace("static inline __m128i a2n128(__m128i v) {", CONST + "\nstatic inline __m128i a2n128(__m128i v) {")

old_a2n128 = """static inline __m128i a2n128(__m128i v) {
    __m128i s0 = _mm_sub_epi8(v, _mm_set1_epi8('0'));
    __m128i sa = _mm_sub_epi8(_mm_or_si128(v, _mm_set1_epi8(0x20)), _mm_set1_epi8('a' - 10));
    __m128i gt = _mm_cmpgt_epi8(s0, _mm_set1_epi8(9));
    return _mm_blendv_epi8(s0, sa, gt);
}"""
new_a2n128 = """static inline __m128i a2n128(__m128i v) {
    __m128i t = _mm_add_epi8(v, L128(K_D0));
    __m128i gt = _mm_cmpgt_epi8(t, L128(K_09));
    return _mm_add_epi8(t, _mm_and_si128(gt, L128(K_07)));
}"""
assert old_a2n128 in src
src = src.replace(old_a2n128, new_a2n128)

old_a2n256 = """static inline __m256i a2n256(__m256i v) {
    __m256i s0 = _mm256_sub_epi8(v, _mm256_set1_epi8('0'));
    __m256i sa = _mm256_sub_epi8(_mm256_or_si256(v, _mm256_set1_epi8(0x20)), _mm256_set1_epi8('a' - 10));
    __m256i gt = _mm256_cmpgt_epi8(s0, _mm256_set1_epi8(9));
    return _mm256_blendv_epi8(s0, sa, gt);
}"""
new_a2n256 = """static inline __m256i a2n256(__m256i v) {
    __m256i t = _mm256_add_epi8(v, L256(K_D0_32));
    __m256i gt = _mm256_cmpgt_epi8(t, L256(K_09_32));
    return _mm256_add_epi8(t, _mm256_and_si256(gt, L256(K_07_32)));
}"""
assert old_a2n256 in src
src = src.replace(old_a2n256, new_a2n256)

old_hex = """    __m128i hi = _mm_and_si128(_mm_srli_epi16(v, 4), _mm_set1_epi8(0x0F));
    __m128i lo = _mm_and_si128(v, _mm_set1_epi8(0x0F));"""
new_hex = """    __m128i hi = _mm_and_si128(_mm_srli_epi16(v, 4), L128(K_0F));
    __m128i lo = _mm_and_si128(v, L128(K_0F));"""
assert old_hex in src
src = src.replace(old_hex, new_hex)

# merge space-mask computation: solve passes isp
old_case_sig = "static char* emit_case(const char* line, int total, char* out) {\n    const char* be = line + total;\n    __m256i v0 = _mm256_loadu_si256((const __m256i*)line);\n    uint32_t m0 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, _mm256_set1_epi8(' ')));\n    if (m0 == 0) return emit_general(line, total, out);\n    int isp = (int)_tzcnt_u32(m0);"
new_case_sig = "static char* emit_case(const char* line, int total, int isp, char* out) {\n    const char* be = line + total;\n    if (isp < 0) return emit_general(line, total, out);"
assert old_case_sig in src
src = src.replace(old_case_sig, new_case_sig)

old_loop = """        __m256i v0 = _mm256_loadu_si256((const __m256i*)p);
        uint32_t m0 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNL));
        int inl;"""
new_loop = """        __m256i v0 = _mm256_loadu_si256((const __m256i*)p);
        uint32_t msp = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VSP));
        uint32_t m0 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNL));
        int inl;"""
assert old_loop in src
src = src.replace(old_loop, new_loop)

src = src.replace("        out = emit_case(p, inl, out);",
                  "        out = emit_case(p, inl, msp ? (int)_tzcnt_u32(msp) : -1, out);")
src = src.replace('    const __m256i VNL = _mm256_set1_epi8(\'\\n\');',
                  '    const __m256i VNL = _mm256_set1_epi8(\'\\n\');\n    const __m256i VSP = _mm256_set1_epi8(\' \');')

open(r"E:\lc_boost\work\addhex_v11.cpp", "w", encoding="utf-8").write(src)
print("v11 written")
