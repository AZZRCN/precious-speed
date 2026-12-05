# -*- coding: utf-8 -*-
"""v10 T2: pack the four 4-digit groups into one register (q2 kept separate)."""
src = open(r"E:\lc_boost\work\adddec_v10.cpp", encoding="latin-1").read()
old = """        uint32_t g0 = uint32_t(uv - a * 10000ULL);
        uint32_t g1 = uint32_t(a - b * 10000ULL);
        uint32_t g2 = uint32_t(b - c * 10000ULL);
        uint32_t g3 = uint32_t(c - e * 10000ULL);
        uint32_t q2 = uint32_t(e);                           // 0..199"""
assert old in src, "groups"
new = """        uint64_t packed = uint64_t(uint16_t(uv - a * 10000ULL)) |
                          (uint64_t(uint16_t(a - b * 10000ULL)) << 16) |
                          (uint64_t(uint16_t(b - c * 10000ULL)) << 32) |
                          (uint64_t(uint16_t(c - e * 10000ULL)) << 48);
        uint32_t q2 = uint32_t(e);                           // 0..199"""
src = src.replace(old, new, 1)

old = """        std::memcpy(sc + 0,  &hint::outTable.t[q2], 4);
        std::memcpy(sc + 4,  &hint::outTable.t[g3], 4);
        std::memcpy(sc + 8,  &hint::outTable.t[g2], 4);
        std::memcpy(sc + 12, &hint::outTable.t[g1], 4);
        std::memcpy(sc + 16, &hint::outTable.t[g0], 4);"""
assert old in src, "table stores"
new = """        std::memcpy(sc + 0,  &hint::outTable.t[q2], 4);
        std::memcpy(sc + 4,  &hint::outTable.t[uint16_t(packed >> 48)], 4);
        std::memcpy(sc + 8,  &hint::outTable.t[uint16_t(packed >> 32)], 4);
        std::memcpy(sc + 12, &hint::outTable.t[uint16_t(packed >> 16)], 4);
        std::memcpy(sc + 16, &hint::outTable.t[uint16_t(packed)], 4);"""
src = src.replace(old, new, 1)
open(r"E:\lc_boost\work\adddec_v10b.cpp", "w", encoding="latin-1").write(src)
print("v10b written")
