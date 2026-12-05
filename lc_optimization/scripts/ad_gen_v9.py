# -*- coding: utf-8 -*-
"""v9: fully parallel 4-digit group extraction from uv (Lemire-style independent
fixed-point divisions, no serial remainder chain)."""
src = open(r"E:\lc_boost\work\adddec_v7.cpp", encoding="latin-1").read()
old = """        uint64_t q1 = uv / 100000000ULL;                 // < 2e11
        uint32_t r1 = uint32_t(uv - q1 * 100000000ULL);
        uint32_t q2 = 0, r2 = uint32_t(q1);
        if (__builtin_expect(q1 >= 100000000ULL, 0)) {   // 0.13% of small_00
            q2 = uint32_t(q1 / 100000000ULL);
            r2 = uint32_t(q1 - uint64_t(q2) * 100000000ULL);
        }
        uint32_t g3 = r2 / 10000u, g2 = r2 - g3 * 10000u;
        uint32_t g1 = r1 / 10000u, g0 = r1 - g1 * 10000u;"""
assert old in src, "divisions anchor"
new = """        // four independent fixed-point divisions (all from uv, no serial remainder chain)
        const uint64_t a = uv / 10000ULL;                    // uv / 1e4
        const uint64_t b = uv / 100000000ULL;                // uv / 1e8
        const uint64_t c = uv / 1000000000000ULL;            // uv / 1e12
        const uint64_t e = uv / 10000000000000000ULL;        // uv / 1e16
        uint32_t g0 = uint32_t(uv - a * 10000ULL);
        uint32_t g1 = uint32_t(a - b * 10000ULL);
        uint32_t g2 = uint32_t(b - c * 10000ULL);
        uint32_t g3 = uint32_t(c - e * 10000ULL);
        uint32_t q2 = uint32_t(e);                           // 0..199"""
src = src.replace(old, new)
open(r"E:\lc_boost\work\adddec_v9.cpp", "w", encoding="latin-1").write(src)
print("v9 written")

# fd-probe of the new format: same file but format reduced to d+advance
probe = src
i = probe.index("    __attribute__((always_inline)) static inline void writeI64Fast(int64_t val, char *&op) {")
j = probe.index("    // one case: signs from the pre-computed '-' mask")
body = """    __attribute__((always_inline)) static inline void writeI64Fast(int64_t val, char *&op) {
        uint64_t neg = uint64_t(val < 0);
        uint64_t m = uint64_t(-int64_t(neg));
        uint64_t uv = (uint64_t(val) ^ m) - m;
        uint32_t d = (uv == 0) ? 1u : decDigits(uv);
        __asm__ volatile("" :: "r"(d), "r"(uv));
        op += d + neg + 1;
    }

"""
open(r"E:\lc_boost\work\adddec_v9fd.cpp", "w", encoding="latin-1").write(probe[:i] + body + probe[j:])
print("v9fd written")
