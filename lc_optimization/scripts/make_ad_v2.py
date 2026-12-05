# -*- coding: utf-8 -*-
"""Generate ADD_DEC v2 (= ADD.CPP + ADD_HEX-v31 architecture) from the original.

Patches:
  1) input mmap with 1-page prologue padding (safe 16B loads before tokens / 64B past end)
  2) fast-path helpers: decParse16/18, writeI64Fast (no stack scratch), adSlowLine
  3) new main loop: single 32B window (dual mask) + optional 2nd window, single call site
Read/write with latin-1 so the original (GBK) comment bytes are preserved verbatim.
"""
import sys

SRC = r"E:\precious_speed\BEST_20260913\ADD.CPP"
OUT = sys.argv[1] if len(sys.argv) > 1 else r"E:\lc_boost\work\adddec_v2.cpp"
PFD = sys.argv[2] if len(sys.argv) > 2 else "512"

src = open(SRC, encoding="latin-1").read()

# ---------------------------------------------------------------- 0) pragma tune
old = '#pragma GCC target("avx2,bmi,bmi2,popcnt,lzcnt")'
assert old in src
src = src.replace(old, '#pragma GCC target("avx2,bmi,bmi2,popcnt,lzcnt,tune=znver3")')

# ---------------------------------------------------------------- 1) input mmap prologue
old_input = """        // === Input mmap (zero-copy) ===
        struct stat status;
        if (fstat(STDIN_FILENO, &status) == 0 && status.st_size > 0) {
            void *p = mmap(nullptr, status.st_size, PROT_READ, MAP_PRIVATE, STDIN_FILENO, 0);
            if (p != MAP_FAILED) {
                // Hint kernel: sequential access + prefetch (reduces TLB miss / page fault stall)
                madvise(p, status.st_size, MADV_SEQUENTIAL | MADV_WILLNEED);
                madvise(p, status.st_size, MADV_HUGEPAGE);
                iCursor = reinterpret_cast<const char *>(p);
                iEnd = iCursor + status.st_size;
                return;
            }
        }"""
assert old_input in src, "input mmap block not found"
new_input = """        // === Input mmap (zero-copy + one anonymous page before/after) ===
        struct stat status;
        if (fstat(STDIN_FILENO, &status) == 0 && status.st_size > 0) {
            size_t n = size_t(status.st_size);
            long pg = sysconf(_SC_PAGESIZE);
            char *res = (char *)mmap(nullptr, n + 2 * size_t(pg), PROT_READ | PROT_WRITE,
                                     MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (res != MAP_FAILED) {
                void *fm = mmap(res + pg, n, PROT_READ,
                                MAP_PRIVATE | MAP_FIXED | MAP_POPULATE, STDIN_FILENO, 0);
                if (fm != MAP_FAILED) {
                    std::memcpy(res + pg - 128, res + pg, 128);
                    iCursor = res + pg;
                    iEnd = res + pg + n;
                    return;
                }
                munmap(res, n + 2 * size_t(pg));
            }
        }"""
src = src.replace(old_input, new_input)

old_fb = """        if (iBuffer == nullptr) {
            void *m = mmap(nullptr, IBUF_SIZE, PROT_READ | PROT_WRITE,
                           MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (m != MAP_FAILED) {
                madvise(m, IBUF_SIZE, MADV_HUGEPAGE);
                iBuffer = static_cast<char *>(m);
            } else {
                static char fb[IBUF_SIZE];
                iBuffer = fb;
            }
        }"""
assert old_fb in src, "fallback block not found"
new_fb = """        if (iBuffer == nullptr) {
            void *m = mmap(nullptr, IBUF_SIZE + 8192, PROT_READ | PROT_WRITE,
                           MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (m != MAP_FAILED) {
                iBuffer = static_cast<char *>(m) + 64;
            } else {
                static char fb[IBUF_SIZE + 8192];
                iBuffer = fb + 64;
            }
        }"""
src = src.replace(old_fb, new_fb)

# ---- flush starts after the 32-byte slack
old_flush = """        ssize_t total = oCursor - oBuffer;
        const char* ptr = oBuffer;"""
assert old_flush in src, "flush block not found"
src = src.replace(old_flush, """        ssize_t total = oCursor - (oBuffer + 32);
        const char* ptr = oBuffer + 32;""")

# ---------------------------------------------------------------- 2) helpers
HELPERS = r"""
    // ================= ADD_HEX-v31 style decimal fast path =================
    template <int N, uint8_t X> struct AdFill16 {
        alignas(16) uint8_t b[16];
        constexpr AdFill16() : b{} { for (int i = 0; i < 16; ++i) b[i] = X; }
    };
    template <int N, uint8_t X> struct AdFill32 {
        alignas(32) uint8_t b[32];
        constexpr AdFill32() : b{} { for (int i = 0; i < 32; ++i) b[i] = X; }
    };
    alignas(16) static constexpr AdFill16<0, uint8_t('0')> AD_K0{};
    alignas(16) static constexpr uint8_t AD_K0A[16] = {
        0x0A, 0x01, 0x0A, 0x01, 0x0A, 0x01, 0x0A, 0x01,
        0x0A, 0x01, 0x0A, 0x01, 0x0A, 0x01, 0x0A, 0x01};   // 10,1 (epi16)
    alignas(16) static constexpr uint8_t AD_K100[16] = {
        0x64, 0x00, 0x01, 0x00, 0x64, 0x00, 0x01, 0x00,
        0x64, 0x00, 0x01, 0x00, 0x64, 0x00, 0x01, 0x00};   // 100,1 (epi32)
    alignas(16) static constexpr uint8_t AD_K1E4[16] = {
        0x10, 0x27, 0x01, 0x00, 0x10, 0x27, 0x01, 0x00,
        0x10, 0x27, 0x01, 0x00, 0x10, 0x27, 0x01, 0x00};   // 10000,1 (epi32)
    alignas(32) static constexpr AdFill32<0, uint8_t('\n')> AD_KNL{};
    alignas(32) static constexpr AdFill32<0, uint8_t(' ')> AD_KSP{};
    // mask keeping the LAST L bytes of a 16B window (end-anchored token load)
    struct AdEndMask {
        alignas(16) uint8_t m[17][16];
        constexpr AdEndMask() : m{} {
            for (int L = 0; L <= 16; ++L)
                for (int i = 0; i < 16; ++i) m[L][i] = (i >= 16 - L) ? 0xFF : 0x00;
        }
    };
    alignas(16) static constexpr AdEndMask AD_ENDMASK{};

    static inline __m128i AdM128(const void *p) {
        __m128i v;
        __asm__("vmovdqa %1, %0" : "=x"(v) : "m"(*(const __m128i *)p));
        return v;
    }
    static inline __m256i AdM256(const void *p) {
        __m256i v;
        __asm__("vmovdqa %1, %0" : "=x"(v) : "m"(*(const __m256i *)p));
        return v;
    }

    // last <=16 decimal digits ending at `end` -> u64
    static inline uint64_t decParse16(const char *end, int len) {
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
    }

    // '-' + decimal + '\n' straight into the output cursor; the five 4-byte
    // groups are stored at their final addresses (leading zeros land before
    // oCursor), so there is no stack scratch / 32B store-forwarding round trip.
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
        alignas(32) char sc[64];
        std::memcpy(sc + 0,  &hint::outTable.t[q2], 4);
        std::memcpy(sc + 4,  &hint::outTable.t[g3], 4);
        std::memcpy(sc + 8,  &hint::outTable.t[g2], 4);
        std::memcpy(sc + 12, &hint::outTable.t[g1], 4);
        std::memcpy(sc + 16, &hint::outTable.t[g0], 4);
        sc[20] = '\n';
        sc[19 - d] = '-';
        std::memcpy(oCursor, sc + 20 - d - neg, 32);
        oCursor += d + neg + 1;
    }

    // long / >18-digit line: original token scanning + Integer path
    static void adSlowLine(hint::Integer &a, hint::Integer &b) {
        const char *sa = iCursor;
        size_t dla;
        size_t nega = size_t(*sa == '-');
        int64_t va = parseSIMD(sa + nega, dla);
        va = nega ? -va : va;
        iCursor = sa + nega + dla;
        if (iCursor < iEnd && *iCursor < 0x21) iCursor++;

        const char *sb = iCursor;
        size_t dlb;
        size_t negb = size_t(*sb == '-');
        int64_t vb = parseSIMD(sb + negb, dlb);
        vb = negb ? -vb : vb;
        iCursor = sb + negb + dlb;
        if (iCursor < iEnd && *iCursor < 0x21) iCursor++;

        if (dla > 0 && dla <= 18 && dlb > 0 && dlb <= 18) {
            writeI64Fast(va + vb);
        } else {
            a.fromCharRange(sa, sa + nega + dla);
            b.fromCharRange(sb, sb + negb + dlb);
            a += b;
            writeHint(a);
            *oCursor++ = '\n';
        }
    }

"""
anchor = "    static inline void readToken(const char *&ptr, size_t &len) {"
assert anchor in src, "anchor for helpers not found"
src = src.replace(anchor, HELPERS + anchor)

# ---------------------------------------------------------------- 3) new main
idx = src.index("int main() {")
new_main = r"""int main() {
    initInput();
    size_t t = 0;
    while (iCursor < iEnd && *iCursor >= '0' && *iCursor <= '9') {
        t = t * 10 + size_t(*iCursor++ - '0');
    }
    if (iCursor < iEnd && *iCursor < 0x21) iCursor++;
    oCursor += 32;   // slack for the backward-writing decimal formatter

    hint::Integer a, b;
    const __m256i VNL = AdM256(AD_KNL.b);
    const __m256i VSP = AdM256(AD_KSP.b);

    while (t--) {
        const char *p = iCursor;
        __builtin_prefetch(p + PFD_C, 0, 0);
        __m256i v0 = _mm256_loadu_si256((const __m256i *)p);
        uint32_t m0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNL)));
        uint32_t msp = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VSP)));
        int inl, isp;
        if (__builtin_expect(m0 != 0, 1)) {
            inl = int(_tzcnt_u32(m0));
            isp = msp ? int(_tzcnt_u32(msp)) : -1;
        } else {
            __m256i v1 = _mm256_loadu_si256((const __m256i *)(p + 32));
            uint32_t m1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNL)));
            if (__builtin_expect(m1 == 0, 0)) {
                adSlowLine(a, b);
                continue;
            }
            uint32_t sp1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VSP)));
            inl = 32 + int(_tzcnt_u32(m1));
            isp = msp ? int(_tzcnt_u32(msp)) : 32 + int(_tzcnt_u32(sp1));
        }
        if (__builtin_expect(isp < 0, 0)) {
            adSlowLine(a, b);
            continue;
        }
        int nega = (p[0] == '-');
        int negb = (p[isp + 1] == '-');
        int diga = isp - nega;
        int digb = inl - isp - 1 - negb;
        if (__builtin_expect((unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18), 1)) {
            uint64_t pa = (diga <= 16) ? decParse16(p + isp, diga) : decParse18(p + isp, diga);
            uint64_t pb = (digb <= 16) ? decParse16(p + inl, digb) : decParse18(p + inl, digb);
            uint64_t ma = uint64_t(-int64_t(nega)), mb = uint64_t(-int64_t(negb));
            int64_t va = int64_t((pa ^ ma) - ma);
            int64_t vb = int64_t((pb ^ mb) - mb);
            iCursor = p + inl + 1;
            writeI64Fast(va + vb);
        } else {
            a.fromCharRange(p, p + isp);
            b.fromCharRange(p + isp + 1, p + inl);
            a += b;
            writeHint(a);
            *oCursor++ = '\n';
            iCursor = p + inl + 1;
        }
    }
    flushOutput();
    return 0;
}
"""
new_main = new_main.replace("PFD_C", PFD)
if PFD == "0":
    new_main = new_main.replace("        __builtin_prefetch(p + 0, 0, 0);\n", "")
src = src[:idx] + new_main

open(OUT, "w", encoding="latin-1").write(src)
print("written", OUT, len(src), "bytes, PFD =", PFD)
