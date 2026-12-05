// Library Checker: addition_of_hex_big_integers
// v9: 64-bit fast path for <=16-digit operands, 128-bit path for 17..18 digits,
//     pshufb digit formatting, limb path for long operands.
#pragma GCC target("avx2,bmi,bmi2,popcnt,lzcnt,tune=znver3")
#ifndef PF_DIST
#define PF_DIST 1024
#endif

#include <cstdint>
#include <cstring>
#include <immintrin.h>
#include <unistd.h>
#ifdef __linux__
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#endif

namespace {

constexpr int PAD = 256;
constexpr size_t INCAP = 9u << 20;
constexpr size_t OUTCAP = 9u << 20;
constexpr int MAXC = 100010;

alignas(1 << 21) static char inbuf_[PAD + INCAP + PAD];
alignas(1 << 21) static char outbuf_[OUTCAP + PAD];
alignas(64) static uint64_t A[MAXC + 4], B[MAXC + 4], R[MAXC + 4];

struct MaskTab {
    alignas(32) uint8_t m[33][32];
    constexpr MaskTab() : m{} {
        for (int L = 0; L <= 32; ++L)
            for (int i = 0; i < 32; ++i) m[L][i] = (i >= 32 - L) ? 0xFF : 0x00;
    }
};
alignas(32) static constexpr MaskTab MT32{};

struct Hex3Tab {
    alignas(64) uint32_t v[512];
    static constexpr char hd(int x) { return x < 10 ? char('0' + x) : char('A' + x - 10); }
    constexpr Hex3Tab() : v{} {
        for (int x = 0; x < 512; ++x) {
            uint32_t b0 = (uint32_t)uint8_t(hd((x >> 8) & 15));
            uint32_t b1 = (uint32_t)uint8_t(hd((x >> 4) & 15));
            uint32_t b2 = (uint32_t)uint8_t(hd(x & 15));
            v[x] = b0 | (b1 << 8) | (b2 << 16) | (uint32_t('E') << 24);
        }
    }
};
alignas(64) static constexpr Hex3Tab H3{};

alignas(32) static constexpr char HEXCH[32] = {
    '0','1','2','3','4','5','6','7','8','9','A','B','C','D','E','F',
    '0','1','2','3','4','5','6','7','8','9','A','B','C','D','E','F'};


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
alignas(32) static constexpr Fill32<0, (uint8_t)'\n'> K_NL_32{};
alignas(32) static constexpr Fill32<0, (uint8_t)' '> K_SP_32{};
// Force a real memory operand: GCC folds constexpr splats into
// "mov $\x; vmovd; vpbroadcastd" (3 uops) inside the hot loop.
static inline __m128i M128(const void* p) {
    __m128i v;
    __asm__("vmovdqa %1, %0" : "=x"(v) : "m"(*(const __m128i*)p));
    return v;
}
static inline __m256i M256(const void* p) {
    __m256i v;
    __asm__("vmovdqa %1, %0" : "=x"(v) : "m"(*(const __m256i*)p));
    return v;
}
template <class C> static inline __m128i L128(const C& c) { return M128(c.v.b); }
template <class C> static inline __m256i L256(const C& c) { return M256(c.v.b); }

static inline __m128i a2n128(__m128i v) {
    __m128i t = _mm_add_epi8(v, L128(K_D0));
    __m128i gt = _mm_cmpgt_epi8(t, L128(K_09));
    return _mm_sub_epi8(t, _mm_and_si128(gt, L128(K_07)));
}
static inline __m256i a2n256(__m256i v) {
    __m256i t = _mm256_add_epi8(v, L256(K_D0_32));
    __m256i gt = _mm256_cmpgt_epi8(t, L256(K_09_32));
    return _mm256_sub_epi8(t, _mm256_and_si256(gt, L256(K_07_32)));
}

static inline uint64_t hexfull(const char* end) {
    __m128i nib = a2n128(_mm_loadu_si128((const __m128i*)(end - 16)));
    __m128i b = _mm_maddubs_epi16(nib, _mm_set1_epi16(0x0110));
    b = _mm_packus_epi16(b, b);
    return __builtin_bswap64((uint64_t)_mm_cvtsi128_si64(b));
}
static inline uint64_t hexpart(const char* end, int L) {
    __m128i nib = a2n128(_mm_loadu_si128((const __m128i*)(end - 16)));
    nib = _mm_and_si128(nib, _mm_load_si128((const __m128i*)(MT32.m[L] + 16)));
    __m128i b = _mm_maddubs_epi16(nib, _mm_set1_epi16(0x0110));
    b = _mm_packus_epi16(b, b);
    return __builtin_bswap64((uint64_t)_mm_cvtsi128_si64(b));
}
static inline void hex16_store(uint64_t val, char* out) {
    val = __builtin_bswap64(val);
    __m128i v = _mm_cvtsi64_si128((long long)val);
    __m128i hi = _mm_and_si128(_mm_srli_epi16(v, 4), L128(K_0F));
    __m128i lo = _mm_and_si128(v, L128(K_0F));
    __m128i nib = _mm_unpacklo_epi8(hi, lo);
    _mm_storeu_si128((__m128i*)out, _mm_shuffle_epi8(_mm_load_si128((const __m128i*)HEXCH), nib));
}

static inline int tok_len(const char* p) {
    const __m256i sp = _mm256_set1_epi8(' ');
    __m256i v = _mm256_loadu_si256((const __m256i*)p);
    uint32_t m = ~(uint32_t)_mm256_movemask_epi8(_mm256_cmpgt_epi8(v, sp));
    if (m) return (int)_tzcnt_u32(m);
    int n = 32;
    for (;;) {
        v = _mm256_loadu_si256((const __m256i*)(p + n));
        m = ~(uint32_t)_mm256_movemask_epi8(_mm256_cmpgt_epi8(v, sp));
        if (m) return n + (int)_tzcnt_u32(m);
        n += 32;
    }
}

static inline int parse_limbs(const char* s, int n, uint64_t* out) {
    int nc = (n + 15) >> 4;
    const char* end = s + n;
    int full = nc - 1;
    for (int c = 0; c < full; ++c) out[c] = hexfull(end - (c << 4));
    int rem = n - (full << 4);
    out[full] = hexpart(s + rem, rem);
    return nc;
}

static inline int mag_cmp(const uint64_t* a, int na, const uint64_t* b, int nb) {
    if (na != nb) return na > nb ? 1 : -1;
    for (int i = na - 1; i >= 0; --i)
        if (a[i] != b[i]) return a[i] > b[i] ? 1 : -1;
    return 0;
}

static const char* g_next = nullptr;
static char* emit_general(const char* line, int total, char* out) {
    const char* lend = total < 0 ? line + (1u << 28) : line + total;
    const char* p = line;
    while (p < lend && *p <= ' ') ++p;
    int sa = (*p == '-');
    p += sa;
    const char* a0 = p;
    int la = tok_len(p);
    p += la;
    while (p < lend && *p <= ' ') ++p;
    int sb = (*p == '-');
    p += sb;
    const char* b0 = p;
    int lb = tok_len(p);
    g_next = p + lb;
    while (*g_next && *g_next != '\n') ++g_next;
    ++g_next;

    int nca = parse_limbs(a0, la, A);
    int ncb = parse_limbs(b0, lb, B);
    while (nca > 1 && A[nca - 1] == 0) --nca;
    while (ncb > 1 && B[ncb - 1] == 0) --ncb;

    int ncr, rsign;
    if (sa == sb) {
        int minc = nca < ncb ? nca : ncb;
        int maxc = nca > ncb ? nca : ncb;
        const uint64_t* L = (nca >= ncb) ? A : B;
        unsigned char c = 0;
        int i = 0;
        for (; i < minc; ++i) c = _addcarry_u64(c, A[i], B[i], (unsigned long long*)&R[i]);
        for (; i < maxc; ++i) c = _addcarry_u64(c, L[i], 0, (unsigned long long*)&R[i]);
        if (c) R[maxc++] = 1;
        ncr = maxc;
        rsign = sa;
    } else {
        int cmp = mag_cmp(A, nca, B, ncb);
        if (cmp == 0) {
            *out++ = '0';
            *out++ = '\n';
            return out;
        }
        const uint64_t* big = cmp > 0 ? A : B;
        const uint64_t* small = cmp > 0 ? B : A;
        int nbig = cmp > 0 ? nca : ncb;
        int nsmall = cmp > 0 ? ncb : nca;
        rsign = cmp > 0 ? sa : sb;
        unsigned char br = 0;
        int i = 0;
        for (; i < nsmall; ++i) br = _subborrow_u64(br, big[i], small[i], (unsigned long long*)&R[i]);
        for (; i < nbig; ++i) br = _subborrow_u64(br, big[i], 0, (unsigned long long*)&R[i]);
        ncr = nbig;
    }
    while (ncr > 1 && R[ncr - 1] == 0) --ncr;

    if (rsign && !(ncr == 1 && R[0] == 0)) *out++ = '-';
    uint64_t top = R[ncr - 1];
    uint64_t tb = 64 - _lzcnt_u64(top);
    int d = (int)((tb + 3) >> 2);
    d += (d == 0);
    hex16_store(top << (64 - 4 * d), out);
    out += d;
    for (int c = ncr - 2; c >= 0; --c) {
        hex16_store(R[c], out);
        out += 16;
    }
    *out++ = '\n';
    return out;
}

static char* emit_case(const char* line, int total, int isp, char* out) {
    const char* be = line + total;
    if (isp < 0) return emit_general(line, total, out);
    int sa = (line[0] == '-');
    int sb = (line[isp + 1] == '-');
    int la = isp - sa;
    int lb = total - isp - 1 - sb;
    const char* ae = line + isp;
    if (la > 16 || lb > 16) {
        if (la > 18 || lb > 18) return emit_general(line, total, out);
        // 17..18 digit path
        __m256i na = _mm256_and_si256(a2n256(_mm256_loadu_si256((const __m256i*)(ae - 32))),
                                      _mm256_load_si256((const __m256i*)MT32.m[la]));
        __m256i nb = _mm256_and_si256(a2n256(_mm256_loadu_si256((const __m256i*)(be - 32))),
                                      _mm256_load_si256((const __m256i*)MT32.m[lb]));
        __m256i pka = _mm256_packus_epi16(_mm256_maddubs_epi16(na, _mm256_set1_epi16(0x0110)),
                                          _mm256_setzero_si256());
        __m256i pkb = _mm256_packus_epi16(_mm256_maddubs_epi16(nb, _mm256_set1_epi16(0x0110)),
                                          _mm256_setzero_si256());
        uint64_t ah = __builtin_bswap64((uint64_t)_mm_cvtsi128_si64(_mm256_castsi256_si128(pka)));
        uint64_t al = __builtin_bswap64((uint64_t)_mm_cvtsi128_si64(_mm256_extracti128_si256(pka, 1)));
        uint64_t bh = __builtin_bswap64((uint64_t)_mm_cvtsi128_si64(_mm256_castsi256_si128(pkb)));
        uint64_t bl = __builtin_bswap64((uint64_t)_mm_cvtsi128_si64(_mm256_extracti128_si256(pkb, 1)));
        uint64_t rh, rl;
        int sign;
        if (sa == sb) {
            rl = al + bl;
            rh = ah + bh + (rl < al);
            sign = sa;
        } else {
            bool age = (ah != bh) ? (ah > bh) : (al >= bl);
            if (age) {
                rl = al - bl;
                rh = ah - bh - (al < bl);
                sign = sa;
            } else {
                rl = bl - al;
                rh = bh - ah - (bl < al);
                sign = sb;
            }
        }
        int dh = rh ? 64 - (int)_lzcnt_u64(rh) : 0;
        int dl = rl ? 64 - (int)_lzcnt_u64(rl) : 0;
        int bits = dh ? 64 + dh : dl;
        int d = (bits + 3) >> 2;
        d += (d == 0);
        int ndh = d - 16;
        ndh &= ~(ndh >> 31);
        char* dst = out;
        *dst = '-';
        dst += sign & (bits != 0);
        uint32_t hs = H3.v[(int)rh] >> (8 * (3 - ndh));
        __builtin_memcpy(dst, &hs, 4);
        hex16_store(rl << (4 * (16 - (d - ndh))), dst + ndh);
        out = dst + d;
        *out++ = '\n';
        return out;
    }

    // 64-bit fast path (<=16 digits each)
    uint64_t a = hexpart(ae, la);
    uint64_t b = hexpart(be, lb);
    uint64_t v;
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
    }
    if (__builtin_expect(carry, 0)) {
        char* dst = out;
        *dst = '-';
        dst += sign;
        *dst = '1';
        hex16_store(v, dst + 1);
        out = dst + 17;
        *out++ = '\n';
        return out;
    }
    uint32_t bits = v ? (uint32_t)(64 - _lzcnt_u64(v)) : 0u;
    uint32_t d = (bits + 3) >> 2;
    d += (d == 0);
    char* dst = out;
    *dst = '-';
    dst += sign & (bits != 0);
    hex16_store(v << (4 * (16 - d)), dst);
    out = dst + d;
    *out++ = '\n';
    return out;
}

static inline char* solve(const char* in, char* out) {
    const __m256i VNL = L256(K_NL_32);
    const __m256i VSP = L256(K_SP_32);
    const char* p = in;
    while (*p < '0') ++p;
    uint32_t T = 0;
    while (*p > ' ') T = T * 10 + (uint32_t)(*p++ - '0');
    while (*p <= ' ') ++p;

    for (uint32_t t = 0; t < T; ++t) {
        __builtin_prefetch(p + PF_DIST, 0, 0);
#ifdef PF_W
        __builtin_prefetch(out + PF_W, 1, 0);
#endif
        __m256i v0 = _mm256_loadu_si256((const __m256i*)p);
        uint32_t msp = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VSP));
        uint32_t m0 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNL));
        int inl, isp;
        if (__builtin_expect(m0 != 0, 1)) {
            inl = (int)_tzcnt_u32(m0);
            isp = msp ? (int)_tzcnt_u32(msp) : -1;
        } else {                                     // no newline in first 32B window
            __m256i v1 = _mm256_loadu_si256((const __m256i*)(p + 32));
            uint32_t m1 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNL));
            if (__builtin_expect(m1 == 0, 0)) {      // >64B line: single-pass general path
                out = emit_general(p, -1, out);
                p = g_next;
                continue;
            }
            uint32_t sp1 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VSP));
            inl = 32 + (int)_tzcnt_u32(m1);
            isp = msp ? (int)_tzcnt_u32(msp) : 32 + (int)_tzcnt_u32(sp1);
        }
        out = emit_case(p, inl, isp, out);
        p += inl + 1;
    }
    return out;
}

#ifndef PF_DIST
#define PF_DIST 1024
#endif

}  // namespace

#ifdef BENCH
#include <chrono>
#include <cstdio>
#include <cstdlib>
#ifdef _WIN32
#include <windows.h>
#endif
int main(int argc, char** argv) {
    FILE* f = fopen(argv[1], "rb");
    if (!f) return 2;
    size_t len = fread(inbuf_ + PAD, 1, INCAP, f);
    fclose(f);
    memset(inbuf_ + PAD + len, 0, 64);
    inbuf_[PAD + len] = '\n';
#ifdef _WIN32
    SetPriorityClass(GetCurrentProcess(), HIGH_PRIORITY_CLASS);
    SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)2);
#endif
    int K = argc > 3 ? atoi(argv[3]) : 20;
    double best = 1e30;
    char* end = nullptr;
    for (int k = 0; k < K; ++k) {
        auto t0 = std::chrono::steady_clock::now();
        end = solve(inbuf_ + PAD, outbuf_);
        auto t1 = std::chrono::steady_clock::now();
        double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
        if (ms < best) best = ms;
    }
    size_t olen = (size_t)(end - outbuf_);
    fprintf(stderr, "best=%.3f ms  out=%zu bytes\n", best, olen);
    if (argc > 2) {
        FILE* g = fopen(argv[2], "wb");
        fwrite(outbuf_, 1, olen, g);
        fclose(g);
    }
    return 0;
}
#else
int main() {
#ifdef __linux__
    madvise(inbuf_, sizeof(inbuf_), MADV_HUGEPAGE);
    madvise(outbuf_, sizeof(outbuf_), MADV_HUGEPAGE);
#endif
    const char* in = nullptr;
    size_t len = 0;
#ifdef __linux__
    struct stat st;
    if (fstat(0, &st) == 0 && S_ISREG(st.st_mode) && st.st_size > 0) {
        size_t n = (size_t)st.st_size;
        long pg = sysconf(_SC_PAGESIZE);
        char* res = (char*)mmap(nullptr, n + 2 * (size_t)pg, PROT_READ | PROT_WRITE,
                                MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (res != MAP_FAILED) {
            void* m = mmap(res + pg, n, PROT_READ, MAP_PRIVATE | MAP_FIXED | MAP_POPULATE, 0, 0);
            if (m != MAP_FAILED) {
                memcpy(res + pg - 128, res + pg, 128);
                in = res + pg;
                len = n;
            } else {
                munmap(res, n + 2 * (size_t)pg);
            }
        }
    }
#endif
    if (!in) {
        for (;;) {
            ssize_t r = read(0, inbuf_ + PAD + len, INCAP - len);
            if (r <= 0) break;
            len += (size_t)r;
        }
        memset(inbuf_ + PAD + len, 0, 64);
        inbuf_[PAD + len] = '\n';
        in = inbuf_ + PAD;
    }
    char* ob = outbuf_;
#if defined(__linux__)
    ob += ((uintptr_t)in + 2048 - (uintptr_t)ob) & 4095u;
#endif
    char* end = solve(in, ob);
    size_t n = (size_t)(end - ob), off = 0;
    while (off < n) {
        ssize_t w = write(1, ob + off, n - off);
        if (w <= 0) break;
        off += (size_t)w;
    }
    return 0;
}
#endif
