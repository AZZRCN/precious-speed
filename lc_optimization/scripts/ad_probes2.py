"""Probe C: keep divisions + table + scratch stores, replace only the 32B copy."""
base = open(r"E:\lc_boost\work\adddec_pf1024.cpp", encoding="latin-1").read()
start = base.index("    static inline void writeI64Fast(int64_t val) {")
end = base.index("    // long / >18-digit line: original token scanning + Integer path")

probeC = """    static inline void writeI64Fast(int64_t val) {
        uint64_t neg = uint64_t(val < 0);
        uint64_t m = uint64_t(-int64_t(neg));
        uint64_t uv = (uint64_t(val) ^ m) - m;
        uint64_t q1 = uv / 100000000ULL;
        uint32_t r1 = uint32_t(uv - q1 * 100000000ULL);
        uint32_t q2 = 0, r2 = uint32_t(q1);
        if (__builtin_expect(q1 >= 100000000ULL, 0)) {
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
        sc[20] = '\\n';
        sc[19 - d] = '-';
        char c = sc[20 - d - neg];
        oCursor[0] = c;
        oCursor[d + neg] = '\\n';
        oCursor += d + neg + 1;
    }

"""
open(r"E:\lc_boost\work\adddec_probe_bytedst.cpp", "w", encoding="latin-1").write(base[:start] + probeC + base[end:])
print("probeC written")
