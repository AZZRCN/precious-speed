"""v6b: replace the two 32-bit /1e4 divisions with one vpmuludq pair (lead's suggestion)."""
base = open(r"E:\lc_boost\work\adddec_slim6.cpp", encoding="latin-1").read()
old = """        uint32_t g3 = r2 / 10000u, g2 = r2 - g3 * 10000u;
        uint32_t g1 = r1 / 10000u, g0 = r1 - g1 * 10000u;"""
assert old in base
new = """        // one vpmuludq handles both /10000 (r2 in lane0, r1 in lane2)
        __m128i vr = _mm_set_epi32(0, (int)r1, 0, (int)r2);
        __m128i vq = _mm_srli_epi64(
            _mm_mul_epu32(vr, _mm_set1_epi64x(0xd1b71759ULL)), 45);
        __m128i vrem = _mm_sub_epi64(_mm_set_epi64x((long long)r1, (long long)r2),
                                     _mm_mul_epu32(vq, _mm_set1_epi64x(10000)));
        uint32_t g3 = uint32_t(_mm_cvtsi128_si64(vq));
        uint32_t g1 = uint32_t(_mm_extract_epi64(vq, 1));
        uint32_t g2 = uint32_t(_mm_cvtsi128_si64(vrem));
        uint32_t g0 = uint32_t(_mm_extract_epi64(vrem, 1));"""
base = base.replace(old, new)
open(r"E:\lc_boost\work\adddec_s6vmul.cpp", "w", encoding="latin-1").write(base)
print("s6vmul written")
