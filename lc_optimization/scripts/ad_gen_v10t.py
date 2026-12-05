# -*- coding: utf-8 -*-
"""v10t: replace the 5 table lookups with multiply-based 4-digit -> 4 ASCII conversion."""
src = open(r"E:\lc_boost\work\adddec_v9.cpp", encoding="latin-1").read()

helper = """    static inline uint32_t d4ascii(uint32_t g) {   // g < 10000 -> 4 ASCII bytes (LE)
        uint32_t hi = g / 100, lo = g - hi * 100;
        uint32_t t1 = (hi * 205u) >> 11, o1 = hi - t1 * 10;
        uint32_t t2 = (lo * 205u) >> 11, o2 = lo - t2 * 10;
        return (t1 + '0') | ((o1 + '0') << 8) | ((t2 + '0') << 16) | ((o2 + '0') << 24);
    }

"""
anchor = "    __attribute__((always_inline)) static inline void writeI64Fast(int64_t val, char *&op) {"
assert anchor in src
src = src.replace(anchor, helper + anchor, 1)

old = """        std::memcpy(sc + 0,  &hint::outTable.t[q2], 4);
        std::memcpy(sc + 4,  &hint::outTable.t[g3], 4);
        std::memcpy(sc + 8,  &hint::outTable.t[g2], 4);
        std::memcpy(sc + 12, &hint::outTable.t[g1], 4);
        std::memcpy(sc + 16, &hint::outTable.t[g0], 4);"""
assert old in src, "table anchors"
new = """        uint32_t w0 = d4ascii(q2), w1 = d4ascii(g3), w2 = d4ascii(g2), w3 = d4ascii(g1), w4 = d4ascii(g0);
        std::memcpy(sc + 0,  &w0, 4);
        std::memcpy(sc + 4,  &w1, 4);
        std::memcpy(sc + 8,  &w2, 4);
        std::memcpy(sc + 12, &w3, 4);
        std::memcpy(sc + 16, &w4, 4);"""
src = src.replace(old, new)
open(r"E:\lc_boost\work\adddec_v10t.cpp", "w", encoding="latin-1").write(src)
print("v10t written")
