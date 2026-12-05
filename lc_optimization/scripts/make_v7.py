# -*- coding: utf-8 -*-
"""v7: clean standalone rewrite = v5 fast path + limb long path, no big-int library."""
src = open(r"E:\lc_boost\work\adddec_v6h.cpp", encoding="latin-1").read()
idx = src.rindex("#include <cstdio>")
body = src[idx:]

PRELUDE = r'''// ADD_DEC: Library Checker addition_of_big_integers (decimal)
// Standalone rewrite: no big-integer library.
//   fast path (<=18 digits): u64 + SIMD madd chains
//   long path  (>18 digits): base-10000 limbs (uint32) with carry/borrow chains
#pragma GCC target("avx2,bmi,bmi2,popcnt,lzcnt,tune=znver3")
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <immintrin.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>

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

'''
s = PRELUDE + body

# ---- 1) adEmitOne: drop Integer params, long branch -> emitLong
old = """    __attribute__((always_inline)) static inline char *adEmitOne(
        const char *p, int isp, int inl, uint32_t mneg, char *op,
        hint::Integer &a, hint::Integer &b) {"""
assert old in s, "adEmitOne sig"
s = s.replace(old, """    static char *emitLong(const char *p, int isp, int inl, char *op);

    __attribute__((always_inline)) static inline char *adEmitOne(
        const char *p, int isp, int inl, uint32_t mneg, char *op) {""")

old = """        } else {
            iCursor = p;
            oCursor = op;
            a.fromCharRange(p, p + isp);
            b.fromCharRange(p + isp + 1, p + inl);
            a += b;
            writeHint(a);
            *oCursor++ = '\\n';
            op = oCursor;
        }
        return op;
    }"""
assert old in s, "adEmitOne else"
s = s.replace(old, """        } else {
            op = emitLong(p, isp, inl, op);
        }
        return op;
    }""")

# ---- 2) adSlowLine: scan then emitLong
old = """    static void adSlowLine(hint::Integer &a, hint::Integer &b) {
        (void)a; (void)b;
        const __m256i vsp = _mm256_set1_epi8(' ');
        const char *p = iCursor;
        const char *q = scanSpace(p, vsp);
        int isp = int(q - p);
        ++q;
        const char *e = scanSpace(q, vsp);
        int inl = int(e - p);
        int nega = (p[0] == '-');
        int negb = (p[isp + 1] == '-');
        const char *as = p + nega;
        int la = isp - nega;
        const char *bs = p + isp + 1 + negb;
        int lb = inl - isp - 1 - negb;"""
assert old in s, "adSlowLine head"
new = """    static char *emitLong(const char *p, int isp, int inl, char *op) {
        int nega = (p[0] == '-');
        int negb = (p[isp + 1] == '-');
        const char *as = p + nega;
        int la = isp - nega;
        const char *bs = p + isp + 1 + negb;
        int lb = inl - isp - 1 - negb;"""
s = s.replace(old, new)

old = """            int c = cmpLimbs(LA, na, LB, nb);
            if (c == 0) {
                *oCursor++ = '0';
                *oCursor++ = '\\n';
                iCursor = p + inl + 1;
                return;
            }
            if (c > 0) { nr = subLimbs(LA, na, LB, nb, LR); sign = nega; }
            else { nr = subLimbs(LB, nb, LA, na, LR); sign = negb; }
        }
        oCursor = formatLimbs(LR, nr, sign, oCursor);
        iCursor = p + inl + 1;
    }"""
assert old in s, "adSlowLine tail"
new = """            int c = cmpLimbs(LA, na, LB, nb);
            if (c == 0) {
                *op++ = '0';
                *op++ = '\\n';
                return op;
            }
            if (c > 0) { nr = subLimbs(LA, na, LB, nb, LR); sign = nega; }
            else { nr = subLimbs(LB, nb, LA, na, LR); sign = negb; }
        }
        return formatLimbs(LR, nr, sign, op);
    }

    // line longer than 64B: scan the two tokens, then the limb path
    static void adSlowLine() {
        const __m256i vsp = _mm256_set1_epi8(' ');
        const char *p = iCursor;
        const char *q = scanSpace(p, vsp);
        int isp = int(q - p);
        ++q;
        const char *e = scanSpace(q, vsp);
        int inl = int(e - p);
        oCursor = emitLong(p, isp, inl, oCursor);
        iCursor = p + inl + 1;
    }"""
s = s.replace(old, new)

# ---- 3) main: drop Integer globals and update calls
s = s.replace("static hint::Integer a, b;\n", "")
s = s.replace("adSlowLine(a, b);", "adSlowLine();")
s = s.replace("adEmitOne(p, isp1, inl1, uint32_t(mn), op, a, b)", "adEmitOne(p, isp1, inl1, uint32_t(mn), op)")
s = s.replace("uint32_t(mn >> (inl1 + 1)), op, a, b)", "uint32_t(mn >> (inl1 + 1)), op)")
s = s.replace("adEmitOne(p, isp, inl, uint32_t(mn), op, a, b)", "adEmitOne(p, isp, inl, uint32_t(mn), op)")

open(r"E:\lc_boost\work\adddec_v7.cpp", "w", encoding="latin-1").write(s)
print("v7 written", len(s), " (from", len(src), ")")
