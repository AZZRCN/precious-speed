"""v6a: re-associate the divisions so the two 64-bit divides run in parallel.
   a = uv/1e4, b = uv/1e8  (independent)
   g0 = uv - a*1e4 ; g1 = a - b*1e4 ; g3 = b/1e4 ; g2 = b - g3*1e4 (b<1e8 case)
"""
base = open(r"E:\lc_boost\work\adddec_slim6.cpp", encoding="latin-1").read()
old = """        uint64_t q1 = uv / 100000000ULL;                 // < 2e11
        uint32_t r1 = uint32_t(uv - q1 * 100000000ULL);
        uint32_t q2 = 0, r2 = uint32_t(q1);
        if (__builtin_expect(q1 >= 100000000ULL, 0)) {   // 0.13% of small_00
            q2 = uint32_t(q1 / 100000000ULL);
            r2 = uint32_t(q1 - uint64_t(q2) * 100000000ULL);
        }
        uint32_t g3 = r2 / 10000u, g2 = r2 - g3 * 10000u;
        uint32_t g1 = r1 / 10000u, g0 = r1 - g1 * 10000u;"""
assert old in base
new = """        uint64_t a = uv / 10000ULL;                      // uv/1e4
        uint64_t b = uv / 100000000ULL;                  // uv/1e8 (independent of a)
        uint32_t q2 = 0, r2 = uint32_t(b);
        if (__builtin_expect(b >= 100000000ULL, 0)) {    // 0.13% of small_00
            q2 = uint32_t(b / 100000000ULL);
            r2 = uint32_t(b - uint64_t(q2) * 100000000ULL);
        }
        uint32_t g0 = uint32_t(uv - a * 10000ULL);
        uint32_t g1 = uint32_t(a - b * 10000ULL);
        uint32_t g3 = r2 / 10000u, g2 = r2 - g3 * 10000u;"""
base = base.replace(old, new)
open(r"E:\lc_boost\work\adddec_s6div.cpp", "w", encoding="latin-1").write(base)
print("s6div written")
