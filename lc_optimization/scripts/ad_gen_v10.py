# -*- coding: utf-8 -*-
"""v10 T1: hoist the two cases' digit-counts before the stores, so the store addresses
no longer wait on the full format chain."""
src = open(r"E:\lc_boost\work\adddec_v9.cpp", encoding="latin-1").read()

# ---------- 1) split writeI64Fast into fmtAt + wrapper ----------
old = """    __attribute__((always_inline)) static inline void writeI64Fast(int64_t val, char *&op) {
        uint64_t neg = uint64_t(val < 0);
        uint64_t m = uint64_t(-int64_t(neg));
        uint64_t uv = (uint64_t(val) ^ m) - m;
"""
assert old in src, "writeI64Fast head"
new = """    // write the 20-byte image at `op`; uv/neg/d already known.  returns bytes written.
    __attribute__((always_inline)) static inline uint32_t fmtAt(uint64_t uv, uint32_t neg, uint32_t d, char *op) {
"""
src = src.replace(old, new, 1)

old = """        uint32_t d = (uv == 0) ? 1u : decDigits(uv);
        alignas(32) char sc[64];"""
assert old in src, "d line"
src = src.replace(old, """        alignas(32) char sc[64];""", 1)

old = """        std::memcpy(op, sc + 20 - d - neg, 32);
        op += d + neg + 1;
    }"""
assert old in src, "tail"
src = src.replace(old, """        std::memcpy(op, sc + 20 - d - neg, 32);
        return d + neg + 1;
    }

    __attribute__((always_inline)) static inline void writeI64Fast(int64_t val, char *&op) {
        uint32_t neg = uint32_t(val < 0);
        uint64_t m = uint64_t(-int64_t(neg));
        uint64_t uv = (uint64_t(val) ^ m) - m;
        uint32_t d = (uv == 0) ? 1u : decDigits(uv);
        op += fmtAt(uv, neg, d, op);
    }""", 1)

# fmtAt needs its own `neg` as uint32 and d as a parameter -> fix the body's references
# (the body used uint64_t neg and computed d; now d is a param, neg a param)
src = src.replace("""        std::memcpy(sc + 0,  &hint::outTable.t[q2], 4);""",
                  """        std::memcpy(sc + 0,  &hint::outTable.t[q2], 4);""")

# ---------- 2) adEmitOne: expose a value-only fast path ----------
old = """    __attribute__((always_inline)) static inline char *adEmitOne(
        const char *p, int isp, int inl, uint32_t mneg, char *op) {
        int nega = int(mneg & 1u);
        int negb = int((mneg >> (isp + 1)) & 1u);
        int diga = isp - nega;
        int digb = inl - isp - 1 - negb;
        if (__builtin_expect((unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18), 1)) {"""
assert old in src, "adEmitOne head"
new = """    __attribute__((always_inline)) static inline int64_t adValFast(
        const char *p, int isp, int inl, uint32_t mneg, int &isLong) {
        int nega = int(mneg & 1u);
        int negb = int((mneg >> (isp + 1)) & 1u);
        int diga = isp - nega;
        int digb = inl - isp - 1 - negb;
        if (__builtin_expect((unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18), 1)) {"""
src = src.replace(old, new, 1)

old = """            int64_t va = int64_t((pa ^ ma) - ma);
            int64_t vb = int64_t((pb ^ mb) - mb);
            writeI64Fast(va + vb, op);
        } else {
            op = emitLong(p, isp, inl, op);
        }
        return op;
    }"""
assert old in src, "adEmitOne tail"
new = """            int64_t va = int64_t((pa ^ ma) - ma);
            int64_t vb = int64_t((pb ^ mb) - mb);
            isLong = 0;
            return va + vb;
        }
        isLong = 1;
        return 0;
    }

    __attribute__((always_inline)) static inline char *adEmitOne(
        const char *p, int isp, int inl, uint32_t mneg, char *op) {
        int isLong;
        int64_t v = adValFast(p, isp, inl, mneg, isLong);
        if (__builtin_expect(!isLong, 1)) {
            writeI64Fast(v, op);
            return op;
        }
        return emitLong(p, isp, inl, op);
    }"""
src = src.replace(old, new, 1)

# ---------- 3) batch block: both values first, then both stores ----------
old = """                if (isp1 < inl1 && isp2 < inl2) {
                    op = adEmitOne(p, isp1, inl1, uint32_t(mn), op);
                    op = adEmitOne(p + inl1 + 1, isp2 - inl1 - 1, inl2 - inl1 - 1,
                                   uint32_t(mn >> (inl1 + 1)), op);
                    p += inl2 + 1;
                    t -= 2;
                    continue;
                }"""
assert old in src, "batch block"
new = """                if (isp1 < inl1 && isp2 < inl2) {
                    int L1, L2;
                    int64_t v1 = adValFast(p, isp1, inl1, uint32_t(mn), L1);
                    int64_t v2 = adValFast(p + inl1 + 1, isp2 - inl1 - 1, inl2 - inl1 - 1,
                                           uint32_t(mn >> (inl1 + 1)), L2);
                    if (__builtin_expect(!L1 & !L2, 1)) {
                        // both digit counts are known before any store -> store addresses
                        // no longer sit at the end of the format dependency chain
                        uint32_t n1 = uint32_t(v1 < 0), n2 = uint32_t(v2 < 0);
                        uint64_t m1 = uint64_t(-int64_t(n1)), m2 = uint64_t(-int64_t(n2));
                        uint64_t uv1 = (uint64_t(v1) ^ m1) - m1;
                        uint64_t uv2 = (uint64_t(v2) ^ m2) - m2;
                        uint32_t d1 = (uv1 == 0) ? 1u : decDigits(uv1);
                        uint32_t d2 = (uv2 == 0) ? 1u : decDigits(uv2);
                        uint32_t l1 = d1 + n1 + 1;
                        fmtAt(uv1, n1, d1, op);
                        fmtAt(uv2, n2, d2, op + l1);
                        op += l1 + d2 + n2 + 1;
                    } else {
                        op = adEmitOne(p, isp1, inl1, uint32_t(mn), op);
                        op = adEmitOne(p + inl1 + 1, isp2 - inl1 - 1, inl2 - inl1 - 1,
                                       uint32_t(mn >> (inl1 + 1)), op);
                    }
                    p += inl2 + 1;
                    t -= 2;
                    continue;
                }"""
src = src.replace(old, new, 1)
open(r"E:\lc_boost\work\adddec_v10.cpp", "w", encoding="latin-1").write(src)
print("v10 written", len(src))
