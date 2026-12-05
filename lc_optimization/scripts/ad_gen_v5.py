"""v5: table-shift decimal formatter (no stack scratch, no store-forwarding load)."""
base = open(r"E:\lc_boost\work\adddec_pf1024.cpp", encoding="latin-1").read()

start = base.index("    // '-' + decimal + '\\n' straight into the output cursor;")
end = base.index("    // long / >18-digit line: original token scanning + Integer path")

MASK_TAB = r"""    // byte-shift tables: Y = bytes[s, s+32) of V = [g4,g3,g2,g1 | g0,'\n',0...]
    struct AdShiftTab {
        alignas(32) int8_t shl[21][32];
        alignas(32) int8_t shh[21][32];
        constexpr AdShiftTab() : shl{}, shh{} {
            for (int s = 0; s <= 20; ++s) {
                for (int i = 0; i < 32; ++i) { shl[s][i] = -128; shh[s][i] = -128; }
                if (s < 16) {
                    for (int i = 0; i + s < 16; ++i) { shl[s][i] = int8_t(i + s); shl[s][16 + i] = int8_t(i + s); }
                    for (int i = 0; i < s; ++i) shh[s][16 - s + i] = int8_t(i);
                } else {
                    int t = s - 16;
                    for (int i = 0; i + t < 16; ++i) shh[s][i] = int8_t(i + t);
                }
            }
        }
    };
    alignas(32) static constexpr AdShiftTab AD_SHIFT{};
    alignas(32) static constexpr uint8_t AD_DASHV[32] = {
        '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-',
        '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-'};
    alignas(32) static constexpr uint8_t AD_NEGM[2][32] = {
        {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0},
        {0xFF, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};

    static inline void writeI64Fast(int64_t val) {
        uint64_t neg = uint64_t(val < 0);
        uint64_t m = uint64_t(-int64_t(neg));
        uint64_t uv = (uint64_t(val) ^ m) - m;

        uint64_t q1 = uv / 100000000ULL;                 // < 2e11
        uint32_t r1 = uint32_t(uv - q1 * 100000000ULL);
        uint32_t q2 = 0, r2 = uint32_t(q1);
        if (__builtin_expect(q1 >= 100000000ULL, 0)) {   // 0.13% of small_00
            q2 = uint32_t(q1 / 100000000ULL);
            r2 = uint32_t(q1 - uint64_t(q2) * 100000000ULL);
        }
        uint32_t g3 = r2 / 10000u, g2 = r2 - g3 * 10000u;
        uint32_t g1 = r1 / 10000u, g0 = r1 - g1 * 10000u;
        uint32_t d = (uv == 0) ? 1u : decDigits(uv);

        // V = [t[q2], t[g3], t[g2], t[g1] | t[g0], '\n', 0 ...]
        __m128i lo = _mm_cvtsi32_si128((int)hint::outTable.t[q2]);
        lo = _mm_insert_epi32(lo, (int)hint::outTable.t[g3], 1);
        lo = _mm_insert_epi32(lo, (int)hint::outTable.t[g2], 2);
        lo = _mm_insert_epi32(lo, (int)hint::outTable.t[g1], 3);
        __m128i hi = _mm_cvtsi32_si128((int)hint::outTable.t[g0]);
        hi = _mm_insert_epi32(hi, 0x0A, 1);
        __m256i V = _mm256_set_m128i(hi, lo);
        __m256i X = _mm256_permute2x128_si256(V, V, 0x01);

        uint32_t s = 20u - d - uint32_t(neg);
        __m256i Y = V;
        __asm__("vpshufb %1, %0, %0" : "+x"(Y) : "m"(*(const __m256i *)AD_SHIFT.shl[s]));
        __m256i Z = X;
        __asm__("vpshufb %1, %0, %0" : "+x"(Z) : "m"(*(const __m256i *)AD_SHIFT.shh[s]));
        Y = _mm256_or_si256(Y, Z);
        Y = _mm256_blendv_epi8(Y, _mm256_load_si256((const __m256i *)AD_DASHV),
                               _mm256_load_si256((const __m256i *)AD_NEGM[neg]));
        _mm256_storeu_si256((__m256i *)oCursor, Y);
        oCursor += d + neg + 1;
    }

"""
v5 = base[:start] + MASK_TAB + base[end:]
# the original comment block begins a few lines before the function; find the real start marker
open(r"E:\lc_boost\work\adddec_v5.cpp", "w", encoding="latin-1").write(v5)
print("v5 written, size", len(v5))
