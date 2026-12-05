"""v7: signed-mask detection + merged 256-bit two-token parse."""
base = open(r"E:\lc_boost\work\adddec_pf1024.cpp", encoding="latin-1").read()

# --- add 256-bit constants + merged parse helper
anchor = """    // last <=16 decimal digits ending at `end` -> u64"""
assert anchor in base
merged = r"""    alignas(32) static constexpr uint8_t AD_K0_256[32] = {
        '0','0','0','0','0','0','0','0','0','0','0','0','0','0','0','0',
        '0','0','0','0','0','0','0','0','0','0','0','0','0','0','0','0'};
    alignas(32) static constexpr uint8_t AD_K0A_256[32] = {
        0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,
        0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01};
    alignas(32) static constexpr uint8_t AD_K100_256[32] = {
        0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00,
        0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00};
    alignas(32) static constexpr uint8_t AD_K1E4_256[32] = {
        0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00,
        0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00};
    alignas(32) static constexpr uint8_t AD_KNEG[32] = {
        '-','-','-','-','-','-','-','-','-','-','-','-','-','-','-','-',
        '-','-','-','-','-','-','-','-','-','-','-','-','-','-','-','-'};

    // both tokens at once: lane0 = A, lane1 = B (each <=16 digits)
    static inline void decParse2(const char *ea, int la, const char *eb, int lb,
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
        __m256i t3 = _mm256_packus_epi32(t2, t2);
        __m256i t4 = _mm256_madd_epi16(t3, _mm256_load_si256((const __m256i *)AD_K1E4_256));
        __m128i lo = _mm256_castsi256_si128(t4);
        __m128i hi = _mm256_extracti128_si256(t4, 1);
        pa = uint64_t(uint32_t(_mm_cvtsi128_si32(lo))) * 100000000ULL +
             uint64_t(uint32_t(_mm_extract_epi32(lo, 1)));
        pb = uint64_t(uint32_t(_mm_cvtsi128_si32(hi))) * 100000000ULL +
             uint64_t(uint32_t(_mm_extract_epi32(hi, 1)));
    }

""" + anchor
base = base.replace(anchor, merged)
v7 = base

# --- use the merged parse + sign mask in the fast path
old = """        int nega = (p[0] == '-');
        int negb = (p[isp + 1] == '-');
        int diga = isp - nega;
        int digb = inl - isp - 1 - negb;
        if (__builtin_expect((unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18), 1)) {
            uint64_t pa = (diga <= 16) ? decParse16(p + isp, diga) : decParse18(p + isp, diga);
            uint64_t pb = (digb <= 16) ? decParse16(p + inl, digb) : decParse18(p + inl, digb);"""
assert old in v7
new = """        uint32_t mneg = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNEG)));
        int nega = int(mneg & 1u);
        int negb = int((mneg >> (isp + 1)) & 1u);
        int diga = isp - nega;
        int digb = inl - isp - 1 - negb;
        if (__builtin_expect((unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18), 1)) {
            uint64_t pa, pb;
            if (__builtin_expect((diga | digb) <= 16, 1)) {
                decParse2(p + isp, diga, p + inl, digb, pa, pb);
            } else {
                pa = (diga <= 16) ? decParse16(p + isp, diga) : decParse18(p + isp, diga);
                pb = (digb <= 16) ? decParse16(p + inl, digb) : decParse18(p + inl, digb);
            }"""
v7 = v7.replace(old, new)

# VNEG constant in the loop prologue
old_decl = """    const __m256i VNL = AdM256(AD_KNL.b);
    const __m256i VSP = AdM256(AD_KSP.b);"""
assert old_decl in v7
v7 = v7.replace(old_decl, """    const __m256i VNL = AdM256(AD_KNL.b);
    const __m256i VSP = AdM256(AD_KSP.b);
    const __m256i VNEG = AdM256(AD_KNEG);""")

open(r"E:\lc_boost\work\adddec_v7.cpp", "w", encoding="latin-1").write(v7)
print("v7 written")
