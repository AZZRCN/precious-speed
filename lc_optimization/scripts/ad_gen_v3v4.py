"""Generate ADD_DEC format/parse variants from adddec_pf1024.cpp."""
base = open(r"E:\lc_boost\work\adddec_pf1024.cpp", encoding="latin-1").read()

# ---------------------------------------------------------------- v3
# (a) hoist the four parse constants into registers outside the loop
# (b) skip the q2 table lookup when q2 == 0 (99.87% of small_00)
v3 = base
old_parse = """    static inline uint64_t decParse16(const char *end, int len) {
        __m128i v = _mm_loadu_si128((const __m128i *)(end - 16));
        __m128i d = _mm_sub_epi8(v, AdM128(AD_K0.b));
        d = _mm_and_si128(d, _mm_load_si128((const __m128i *)AD_ENDMASK.m[len]));
        __m128i t1 = _mm_maddubs_epi16(d, AdM128(AD_K0A));
        __m128i t2 = _mm_madd_epi16(t1, AdM128(AD_K100));
        __m128i t3 = _mm_packus_epi32(t2, t2);
        __m128i t4 = _mm_madd_epi16(t3, AdM128(AD_K1E4));
        return uint64_t(uint32_t(_mm_cvtsi128_si32(t4))) * 100000000ULL +
               uint64_t(uint32_t(_mm_extract_epi32(t4, 1)));
    }
    // 17..18 digits ending at `end`
    static inline uint64_t decParse18(const char *end, int len) {
        uint64_t lo = decParse16(end, 16);
        uint64_t hv = uint64_t((uint8_t)end[-17]) - '0';
        if (len == 18) hv = (uint64_t((uint8_t)end[-18]) - '0') * 10 + hv;
        return hv * 10000000000000000ULL + lo;
    }"""
assert old_parse in v3
new_parse = """    struct AdParseK { __m128i k0, k0a, k100, k1e4; };
    static inline uint64_t decParse16k(const char *end, int len, const AdParseK &k) {
        __m128i v = _mm_loadu_si128((const __m128i *)(end - 16));
        __m128i d = _mm_sub_epi8(v, k.k0);
        d = _mm_and_si128(d, _mm_load_si128((const __m128i *)AD_ENDMASK.m[len]));
        __m128i t1 = _mm_maddubs_epi16(d, k.k0a);
        __m128i t2 = _mm_madd_epi16(t1, k.k100);
        __m128i t3 = _mm_packus_epi32(t2, t2);
        __m128i t4 = _mm_madd_epi16(t3, k.k1e4);
        return uint64_t(uint32_t(_mm_cvtsi128_si32(t4))) * 100000000ULL +
               uint64_t(uint32_t(_mm_extract_epi32(t4, 1)));
    }
    static inline uint64_t decParse16(const char *end, int len) {
        AdParseK k{AdM128(AD_K0.b), AdM128(AD_K0A), AdM128(AD_K100), AdM128(AD_K1E4)};
        return decParse16k(end, len, k);
    }
    static inline uint64_t decParse18k(const char *end, int len, const AdParseK &k) {
        uint64_t lo = decParse16k(end, 16, k);
        uint64_t hv = uint64_t((uint8_t)end[-17]) - '0';
        if (len == 18) hv = (uint64_t((uint8_t)end[-18]) - '0') * 10 + hv;
        return hv * 10000000000000000ULL + lo;
    }
    static inline uint64_t decParse18(const char *end, int len) {
        AdParseK k{AdM128(AD_K0.b), AdM128(AD_K0A), AdM128(AD_K100), AdM128(AD_K1E4)};
        return decParse18k(end, len, k);
    }"""
v3 = v3.replace(old_parse, new_parse)

old_call = """            uint64_t pa = (diga <= 16) ? decParse16(p + isp, diga) : decParse18(p + isp, diga);
            uint64_t pb = (digb <= 16) ? decParse16(p + inl, digb) : decParse18(p + inl, digb);"""
assert old_call in v3
new_call = """            uint64_t pa = (diga <= 16) ? decParse16k(p + isp, diga, PK) : decParse18k(p + isp, diga, PK);
            uint64_t pb = (digb <= 16) ? decParse16k(p + inl, digb, PK) : decParse18k(p + inl, digb, PK);"""
v3 = v3.replace(old_call, new_call)

old_decl = """    hint::Integer a, b;
    const __m256i VNL = AdM256(AD_KNL.b);
    const __m256i VSP = AdM256(AD_KSP.b);"""
assert old_decl in v3
new_decl = """    hint::Integer a, b;
    const __m256i VNL = AdM256(AD_KNL.b);
    const __m256i VSP = AdM256(AD_KSP.b);
    const AdParseK PK{AdM128(AD_K0.b), AdM128(AD_K0A), AdM128(AD_K100), AdM128(AD_K1E4)};"""
v3 = v3.replace(old_decl, new_decl)

# skip the q2 lookup when it is zero
old_fmt = """        uint32_t d = (uv == 0) ? 1u : decDigits(uv);
        alignas(32) char sc[64];
        std::memcpy(sc + 0,  &hint::outTable.t[q2], 4);"""
assert old_fmt in v3
new_fmt = """        uint32_t d = (uv == 0) ? 1u : decDigits(uv);
        alignas(32) char sc[64];
        if (__builtin_expect(q2 == 0, 1)) {
            std::memcpy(sc + 0, "0000", 4);
        } else {
            std::memcpy(sc + 0, &hint::outTable.t[q2], 4);
        }"""
v3 = v3.replace(old_fmt, new_fmt)
open(r"E:\lc_boost\work\adddec_v3.cpp", "w", encoding="latin-1").write(v3)
print("v3 written")

# ---------------------------------------------------------------- v4: 2-digit table (200B, always L1)
v4 = base
old_hdr = """    struct AdEndMask {"""
new_hdr = """    // 2-digit ASCII pair table (200 B, always L1-resident)
    struct AdPairTab {
        alignas(64) uint16_t v[100];
        constexpr AdPairTab() : v{} {
            for (int i = 0; i < 100; ++i)
                v[i] = uint16_t(uint8_t('0' + i / 10)) | uint16_t(uint8_t('0' + i % 10) << 8);
        }
    };
    alignas(64) static constexpr AdPairTab AD_PAIR{};
    struct AdEndMask {"""
assert old_hdr in v4
v4 = v4.replace(old_hdr, new_hdr)

old_fmt4 = """        uint32_t d = (uv == 0) ? 1u : decDigits(uv);
        alignas(32) char sc[64];
        std::memcpy(sc + 0,  &hint::outTable.t[q2], 4);
        std::memcpy(sc + 4,  &hint::outTable.t[g3], 4);
        std::memcpy(sc + 8,  &hint::outTable.t[g2], 4);
        std::memcpy(sc + 12, &hint::outTable.t[g1], 4);
        std::memcpy(sc + 16, &hint::outTable.t[g0], 4);"""
assert old_fmt4 in v4
new_fmt4 = """        uint32_t d = (uv == 0) ? 1u : decDigits(uv);
        alignas(32) char sc[64];
        uint32_t a0 = (uint32_t(AD_PAIR.v[q2 / 100]) | (uint32_t(AD_PAIR.v[q2 % 100]) << 16));
        uint32_t a1 = (uint32_t(AD_PAIR.v[g3 / 100]) | (uint32_t(AD_PAIR.v[g3 % 100]) << 16));
        uint32_t a2 = (uint32_t(AD_PAIR.v[g2 / 100]) | (uint32_t(AD_PAIR.v[g2 % 100]) << 16));
        uint32_t a3 = (uint32_t(AD_PAIR.v[g1 / 100]) | (uint32_t(AD_PAIR.v[g1 % 100]) << 16));
        uint32_t a4 = (uint32_t(AD_PAIR.v[g0 / 100]) | (uint32_t(AD_PAIR.v[g0 % 100]) << 16));
        std::memcpy(sc + 0,  &a0, 4);
        std::memcpy(sc + 4,  &a1, 4);
        std::memcpy(sc + 8,  &a2, 4);
        std::memcpy(sc + 12, &a3, 4);
        std::memcpy(sc + 16, &a4, 4);"""
v4 = v4.replace(old_fmt4, new_fmt4)
open(r"E:\lc_boost\work\adddec_v4.cpp", "w", encoding="latin-1").write(v4)
print("v4 written")
