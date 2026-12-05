# -*- coding: utf-8 -*-
"""v7s: give each inlined writeI64Fast its own scratch buffer so the two batched
format chains do not serialize through the same stack slot."""
src = open(r"E:\lc_boost\work\adddec_v7.cpp", encoding="latin-1").read()

# 1) writeI64Fast takes an explicit scratch
old = """    __attribute__((always_inline)) static inline void writeI64Fast(int64_t val, char *&op) {"""
assert old in src
src = src.replace(old, """    __attribute__((always_inline)) static inline void writeI64Fast(int64_t val, char *&op, char *sc) {""")
old2 = """        alignas(32) char sc[64];\n"""
assert old2 in src
src = src.replace(old2, "")

# 2) adEmitOne takes and forwards a scratch
old3 = """    __attribute__((always_inline)) static inline char *adEmitOne(
        const char *p, int isp, int inl, uint32_t mneg, char *op) {"""
assert old3 in src
src = src.replace(old3, """    __attribute__((always_inline)) static inline char *adEmitOne(
        const char *p, int isp, int inl, uint32_t mneg, char *op, char *sc) {""")
src = src.replace("writeI64Fast(va + vb, op);", "writeI64Fast(va + vb, op, sc);")

# 3) call sites: two separate scratch buffers
src = src.replace("alignas(32) static uint32_t FA[8], FB[8], FR[8];",
                  "alignas(32) static uint32_t FA[8], FB[8], FR[8];\nalignas(32) static char SC0[64], SC1[64];") \
    if "alignas(32) static uint32_t FA[8], FB[8], FR[8];" in src else src
if "SC0" not in src:
    src = src.replace("namespace hint {", "alignas(32) static char SC0[64], SC1[64];\n\nnamespace hint {", 1)

src = src.replace("op = adEmitOne(p, isp1, inl1, uint32_t(mn), op);",
                  "op = adEmitOne(p, isp1, inl1, uint32_t(mn), op, SC0);")
src = src.replace("uint32_t(mn >> (inl1 + 1)), op);",
                  "uint32_t(mn >> (inl1 + 1)), op, SC1);")
src = src.replace("op = adEmitOne(p, isp, inl, uint32_t(mn), op);",
                  "op = adEmitOne(p, isp, inl, uint32_t(mn), op, SC0);")
open(r"E:\lc_boost\work\adddec_v7s.cpp", "w", encoding="latin-1").write(src)
print("v7s written")
