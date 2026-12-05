# -*- coding: utf-8 -*-
"""Build ADD_DEC v6 from scratch: standalone (no big-int library), base-1e4 limbs for long
operands.  The fast (<=18 digit) helpers are extracted verbatim from v5 (already validated)."""
SRC = r"E:\lc_boost\work\adddec_slim6.cpp"
OUT = r"E:\lc_boost\work\adddec_v6.cpp"

v5 = open(SRC, encoding="latin-1").read()
a = v5.index("    // ================= ADD_HEX-v31 style decimal fast path =================")
b = v5.index("    // one case: signs from the pre-computed '-' mask, merged parse, format")
FAST = v5[a:b]

HEAD = r'''// ADD_DEC: Library Checker addition_of_big_integers (decimal)
// Standalone: no big-integer library.  Fast path (<=18 digits) uses u64 + madd chains;
// long path uses base-10000 limbs (uint32) with a carry chain, no divisions on output.
#pragma GCC target("avx2,bmi,bmi2,popcnt,lzcnt,tune=znver3")

#include <cstdint>
#include <cstring>
#include <immintrin.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>

namespace {

constexpr int PAD = 256;
constexpr size_t INCAP = 8u << 20;
constexpr int MAXL = 500016;            // 4 decimal digits per limb => 2.0M digits
static constexpr size_t OUTSZ = INCAP + 4096;
alignas(1 << 21) static char inbuf_[PAD + INCAP + PAD];
static char *outbuf_ = nullptr;
static uint32_t *LA = nullptr, *LB = nullptr, *LR = nullptr;

static void initBufs() {
    void *o = mmap(nullptr, OUTSZ, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (o == MAP_FAILED) { static char fb[OUTSZ]; o = fb; }
    else madvise(o, OUTSZ, MADV_HUGEPAGE);
    outbuf_ = (char *)o;
    size_t lsz = size_t(MAXL + 4) * 4 * 3;
    void *l = mmap(nullptr, lsz, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (l == MAP_FAILED) { static uint32_t fb[(MAXL + 4) * 3]; l = fb; }
    else madvise(l, lsz, MADV_HUGEPAGE);
    LA = (uint32_t *)l;
    LB = LA + (MAXL + 4);
    LR = LB + (MAXL + 4);
}

static const char *iCursor = nullptr, *iEnd = nullptr;
static char *oCursor = nullptr;

// ---- 4-digit ASCII table ----
namespace hint {
struct OutTable {
    uint32_t t[10000];
    constexpr OutTable() : t() {
        for (int i = 0; i < 10000; i++)
            t[i] = uint32_t(i / 1000 + '0') | (uint32_t(i / 100 % 10 + '0') << 8) |
                   (uint32_t(i / 10 % 10 + '0') << 16) | (uint32_t(i % 10 + '0') << 24);
    }
};
constexpr OutTable outTable{};
}

static inline uint32_t decDigits(uint64_t x) {   // 1..20, x >= 1
    static const uint64_t kPow10[20] = {
        1ULL, 10ULL, 100ULL, 1000ULL, 10000ULL, 100000ULL, 1000000ULL, 10000000ULL,
        100000000ULL, 1000000000ULL, 10000000000ULL, 100000000000ULL, 1000000000000ULL,
        10000000000000ULL, 100000000000000ULL, 1000000000000000ULL, 10000000000000000ULL,
        100000000000000000ULL, 1000000000000000000ULL, 10000000000000000000ULL};
    uint32_t lz = 63u - uint32_t(__builtin_clzll(x));
    uint32_t d = ((lz + 1u) * 1233u) >> 12;
    return d + uint32_t(x >= kPow10[d]);
}

'''

LONG = r'''
    // ================= long path: base-1e4 limbs =================
    // parse a decimal string (no sign) into little-endian base-1e4 limbs
    static int parseLimbs(const char *s, int len, uint32_t *out) {
        const char *end = s + len;
        int n = 0;
        __m128i k0 = _mm_set1_epi8('0');
        __m128i k01 = _mm_set1_epi16(0x010A);
        __m128i k100 = _mm_set1_epi32(0x00010064);
        while (end - s >= 16) {
            end -= 16;
            __m128i d = _mm_sub_epi8(_mm_loadu_si128((const __m128i *)end), k0);
            __m128i t1 = _mm_maddubs_epi16(d, k01);       // 8 x 2-digit
            __m128i t2 = _mm_madd_epi16(t1, k100);        // 4 x 4-digit (MS first)
            t2 = _mm_shuffle_epi32(t2, _MM_SHUFFLE(0, 1, 2, 3));  // reverse -> LS first
            _mm_storeu_si128((__m128i *)(out + n), t2);
            n += 4;
        }
        int rem = int(end - s);
        if (rem > 0) {
            int first = rem & 3;
            if (first == 0) first = 4;
            for (int k = rem - 4; k >= first; k -= 4) {
                uint32_t v = 0;
                for (int j = 0; j < 4; j++) v = v * 10 + uint32_t(s[k + j] - '0');
                out[n++] = v;
            }
            uint32_t v = 0;
            for (int j = 0; j < first; j++) v = v * 10 + uint32_t(s[j] - '0');
            out[n++] = v;
        }
        while (n > 1 && out[n - 1] == 0) --n;
        return n;
    }

    static int cmpLimbs(const uint32_t *a, int na, const uint32_t *b, int nb) {
        if (na != nb) return na > nb ? 1 : -1;
        for (int i = na - 1; i >= 0; --i)
            if (a[i] != b[i]) return a[i] > b[i] ? 1 : -1;
        return 0;
    }

    // r = a + b, returns limb count
    static int addLimbs(const uint32_t *a, int na, const uint32_t *b, int nb, uint32_t *r) {
        int mn = na < nb ? na : nb, mx = na > nb ? na : nb;
        const uint32_t *L = (na >= nb) ? a : b;
        uint32_t c = 0;
        int i = 0;
        for (; i < mn; ++i) {
            uint32_t s = a[i] + b[i] + c;
            uint32_t cy = s >= 10000u;
            r[i] = s - cy * 10000u;
            c = cy;
        }
        for (; i < mx; ++i) {
            uint32_t s = L[i] + c;
            uint32_t cy = s >= 10000u;
            r[i] = s - cy * 10000u;
            c = cy;
        }
        if (c) r[mx++] = 1;
        return mx;
    }

    // r = a - b (requires a >= b)
    static int subLimbs(const uint32_t *a, int na, const uint32_t *b, int nb, uint32_t *r) {
        uint32_t br = 0;
        int i = 0;
        for (; i < nb; ++i) {
            uint32_t bi = b[i] + br;
            uint32_t ai = a[i];
            br = ai < bi;
            r[i] = ai - bi + br * 10000u;
        }
        for (; i < na; ++i) {
            uint32_t ai = a[i];
            uint32_t d1 = ai - br;          // br = borrow-in
            uint32_t nb2 = ai < br;         // borrow-out
            r[i] = d1 + nb2 * 10000u;
            br = nb2;
        }
        int n = na;
        while (n > 1 && r[n - 1] == 0) --n;
        return n;
    }

    static char *formatLimbs(const uint32_t *r, int n, int sign, char *op) {
        if (sign && !(n == 1 && r[0] == 0)) *op++ = '-';
        uint32_t top = r[n - 1];
        char buf[4];
        std::memcpy(buf, &hint::outTable.t[top], 4);
        int skip = 0;
        while (skip < 3 && buf[skip] == '0') ++skip;
        std::memcpy(op, buf + skip, size_t(4 - skip));
        op += 4 - skip;
        for (int i = n - 2; i >= 0; --i) {
            std::memcpy(op, &hint::outTable.t[r[i]], 4);
            op += 4;
        }
        *op++ = '\n';
        return op;
    }

    __attribute__((noinline)) static char *emitLong(
        const char *p, int isp, int inl, int nega, int negb, char *op) {
        const char *as = p + nega;
        int la = isp - nega;
        const char *bs = p + isp + 1 + negb;
        int lb = inl - isp - 1 - negb;
        int na = parseLimbs(as, la, LA);
        int nb = parseLimbs(bs, lb, LB);
        int nr, sign;
        if (nega == negb) {
            nr = addLimbs(LA, na, LB, nb, LR);
            sign = nega;
        } else {
            int c = cmpLimbs(LA, na, LB, nb);
            if (c == 0) {
                *op++ = '0';
                *op++ = '\n';
                return op;
            }
            if (c > 0) { nr = subLimbs(LA, na, LB, nb, LR); sign = nega; }
            else { nr = subLimbs(LB, nb, LA, na, LR); sign = negb; }
        }
        return formatLimbs(LR, nr, sign, op);
    }

'''

DISPATCH = r'''
    __attribute__((always_inline)) static inline char *adEmitOne(
        const char *p, int isp, int inl, uint32_t mneg, char *op) {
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
            }
            uint64_t ma = uint64_t(-int64_t(nega)), mb = uint64_t(-int64_t(negb));
            int64_t va = int64_t((pa ^ ma) - ma);
            int64_t vb = int64_t((pb ^ mb) - mb);
            writeI64Fast(va + vb, op);
        } else {
            op = emitLong(p, isp, inl, int(p[0] == '-'), int(p[isp + 1] == '-'), op);
        }
        return op;
    }

'''

MAIN = r'''}  // namespace

int main() {
    initBufs();
    // ---- input ----
    size_t n = 0;
    const char *in = nullptr;
    struct stat st;
    if (fstat(STDIN_FILENO, &st) == 0 && S_ISREG(st.st_mode) && st.st_size > 0) {
        size_t sz = size_t(st.st_size);
        long pg = sysconf(_SC_PAGESIZE);
        char *res = (char *)mmap(nullptr, sz + 2 * size_t(pg), PROT_READ | PROT_WRITE,
                                 MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (res != MAP_FAILED) {
            void *fm = mmap(res + pg, sz, PROT_READ,
                            MAP_PRIVATE | MAP_FIXED | MAP_POPULATE, STDIN_FILENO, 0);
            if (fm != MAP_FAILED) {
                std::memcpy(res + pg - 128, res + pg, 128);
                in = res + pg;
                n = sz;
            } else {
                munmap(res, sz + 2 * size_t(pg));
            }
        }
    }
    if (!in) {
        for (;;) {
            ssize_t r = read(STDIN_FILENO, inbuf_ + PAD + n, INCAP - n);
            if (r <= 0) break;
            n += size_t(r);
        }
        std::memset(inbuf_ + PAD + n, 0, 64);
        inbuf_[PAD + n] = '\n';
        in = inbuf_ + PAD;
    }
    iCursor = in;
    iEnd = in + n;
    oCursor = outbuf_ + 32;

    // ---- T ----
    size_t t = 0;
    while (iCursor < iEnd && *iCursor >= '0' && *iCursor <= '9')
        t = t * 10 + size_t(*iCursor++ - '0');
    if (iCursor < iEnd && *iCursor < 0x21) iCursor++;

    const __m256i VNL = AdM256(AD_KNL.b);
    const __m256i VSP = AdM256(AD_KSP.b);
    const __m256i VNEG = AdM256(AD_KNEG);

    const char *p = iCursor;
    char *op = oCursor;
    while (t) {
        __builtin_prefetch(p + 1024, 0, 0);
        __m256i v0 = _mm256_loadu_si256((const __m256i *)p);
        __m256i v1 = _mm256_loadu_si256((const __m256i *)(p + 32));
        uint32_t n0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNL)));
        uint32_t n1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNL)));
        uint32_t s0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VSP)));
        uint32_t s1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VSP)));
        uint32_t g0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNEG)));
        uint32_t g1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNEG)));
        uint64_t nm = uint64_t(n0) | (uint64_t(n1) << 32);
        uint64_t sp = uint64_t(s0) | (uint64_t(s1) << 32);
        uint64_t mn = uint64_t(g0) | (uint64_t(g1) << 32);

        if (__builtin_expect(n0 != 0, 1) && t >= 2) {
            int inl1 = int(_tzcnt_u32(n0));
            uint64_t rest = nm & (~0ULL << (inl1 + 1));
            if (rest != 0) {
                int inl2 = int(_tzcnt_u64(rest));
                uint64_t lowmask = (1ULL << (inl1 + 1)) - 1;
                int isp1 = int(_tzcnt_u64(sp & lowmask));
                int isp2 = int(_tzcnt_u64(sp & ~lowmask));
                if (isp1 < inl1 && isp2 < inl2) {
                    op = adEmitOne(p, isp1, inl1, uint32_t(mn), op);
                    op = adEmitOne(p + inl1 + 1, isp2 - inl1 - 1, inl2 - inl1 - 1,
                                   uint32_t(mn >> (inl1 + 1)), op);
                    p += inl2 + 1;
                    t -= 2;
                    continue;
                }
            }
        }
        int inl, isp;
        if (__builtin_expect(n0 != 0, 1)) {
            inl = int(_tzcnt_u32(n0));
            isp = s0 ? int(_tzcnt_u32(s0)) : -1;
        } else if (n1 != 0) {
            inl = 32 + int(_tzcnt_u32(n1));
            isp = s0 ? int(_tzcnt_u32(s0))
                     : (s1 ? 32 + int(_tzcnt_u32(s1)) : -1);
        } else {                              // line longer than 64B: SIMD scan
            const char *q = p;
            for (;;) {
                __m256i vv = _mm256_loadu_si256((const __m256i *)q);
                uint32_t m = uint32_t(_mm256_movemask_epi8(
                    _mm256_cmpeq_epi8(_mm256_max_epu8(vv, VSP), VSP)));
                if (m) { q += _tzcnt_u32(m); break; }
                q += 32;
            }
            isp = int(q - p);
            ++q;
            for (;;) {
                __m256i vv = _mm256_loadu_si256((const __m256i *)q);
                uint32_t m = uint32_t(_mm256_movemask_epi8(
                    _mm256_cmpeq_epi8(_mm256_max_epu8(vv, VSP), VSP)));
                if (m) { q += _tzcnt_u32(m); break; }
                q += 32;
            }
            inl = int(q - p);
        }
        op = adEmitOne(p, isp, inl, uint32_t(mn), op);
        p += inl + 1;
        t -= 1;
    }
    oCursor = op;
    size_t olen = size_t(oCursor - (outbuf_ + 32)), off = 0;
    while (off < olen) {
        ssize_t w = write(STDOUT_FILENO, outbuf_ + 32 + off, olen - off);
        if (w <= 0) break;
        off += size_t(w);
    }
    return 0;
}
'''

open(OUT, "w", encoding="latin-1").write(HEAD + FAST + LONG + DISPATCH + MAIN)
print("v6 written", len(HEAD + FAST + LONG + DISPATCH + MAIN))
