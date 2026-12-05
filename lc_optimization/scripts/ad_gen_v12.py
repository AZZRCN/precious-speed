# -*- coding: utf-8 -*-
"""v12: shape-specialised loop for "many short lines" (small_00 shape): no long-path
dispatch, no long-line scan, no isLong plumbing.  Falls back to the generic loop as soon
as a line does not fit the shape."""
src = open(r"E:\lc_boost\work\adddec_v10.cpp", encoding="latin-1").read()

# ---- 1) split adValFast into a no-check core + the checked wrapper ----
old = """    __attribute__((always_inline)) static inline int64_t adValFast(
        const char *p, int isp, int inl, uint32_t mneg, int &isLong) {
        int nega = int(mneg & 1u);
        int negb = int((mneg >> (isp + 1)) & 1u);
        int diga = isp - nega;
        int digb = inl - isp - 1 - negb;
        if (__builtin_expect((unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18), 1)) {"""
assert old in src, "adValFast head"
new = """    // assumes both tokens hold 1..18 digits
    __attribute__((always_inline)) static inline int64_t adValCore(
        const char *p, int isp, int inl, uint32_t mneg) {
        int nega = int(mneg & 1u);
        int negb = int((mneg >> (isp + 1)) & 1u);
        int diga = isp - nega;
        int digb = inl - isp - 1 - negb;
        {"""
src = src.replace(old, new, 1)

old = """            isLong = 0;
            return va + vb;
        }
        isLong = 1;
        return 0;
    }"""
assert old in src, "adValFast tail"
new = """            return va + vb;
        }
    }

    __attribute__((always_inline)) static inline int64_t adValFast(
        const char *p, int isp, int inl, uint32_t mneg, int &isLong) {
        int nega = int(mneg & 1u);
        int negb = int((mneg >> (isp + 1)) & 1u);
        int diga = isp - nega;
        int digb = inl - isp - 1 - negb;
        if (__builtin_expect((unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18), 1)) {
            isLong = 0;
            return adValCore(p, isp, inl, mneg);
        }
        isLong = 1;
        return 0;
    }

    __attribute__((always_inline)) static inline bool shortShape(const char *p, int isp, int inl, uint32_t mneg) {
        int nega = int(mneg & 1u);
        int negb = int((mneg >> (isp + 1)) & 1u);
        int diga = isp - nega;
        int digb = inl - isp - 1 - negb;
        return (unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18);
    }"""
src = src.replace(old, new, 1)

# ---- 2) specialised loop ----
anchor = "}\n\nint main() {"
assert anchor in src
SPEC = r'''    // shape-specialised loop: every line has its '\n' and ' ' inside the 64B window and
    // both tokens hold 1..18 digits.  Bails out (returns early) if that ever fails.
    static const char *runShort(const char *p, size_t &t, char *&op) {
        const __m256i VNL = AdM256(AD_KNL.b);
        const __m256i VSP = AdM256(AD_KSP.b);
        const __m256i VNEG = AdM256(AD_KNEG);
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
            if (__builtin_expect(n0 == 0 && n1 == 0, 0)) {   // line too long: give up
                return p;
            }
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
                    if (isp1 < inl1 && isp2 < inl2 &&
                        shortShape(p, isp1, inl1, uint32_t(mn)) &&
                        shortShape(p + inl1 + 1, isp2 - inl1 - 1, inl2 - inl1 - 1,
                                   uint32_t(mn >> (inl1 + 1)))) {
                        int64_t v1 = adValCore(p, isp1, inl1, uint32_t(mn));
                        int64_t v2 = adValCore(p + inl1 + 1, isp2 - inl1 - 1, inl2 - inl1 - 1,
                                               uint32_t(mn >> (inl1 + 1)));
                        uint32_t n1b = uint32_t(v1 < 0), n2b = uint32_t(v2 < 0);
                        uint64_t q1 = uint64_t(-int64_t(n1b)), q2 = uint64_t(-int64_t(n2b));
                        uint64_t uv1 = (uint64_t(v1) ^ q1) - q1;
                        uint64_t uv2 = (uint64_t(v2) ^ q2) - q2;
                        uint32_t d1 = (uv1 == 0) ? 1u : decDigits(uv1);
                        uint32_t d2 = (uv2 == 0) ? 1u : decDigits(uv2);
                        uint32_t l1 = d1 + n1b + 1;
                        fmtAt(uv1, n1b, d1, op);
                        fmtAt(uv2, n2b, d2, op + l1);
                        op += l1 + d2 + n2b + 1;
                        p += inl2 + 1;
                        t -= 2;
                        continue;
                    }
                    return p;
                }
            }
            int inl, isp;
            if (n0 != 0) {
                inl = int(_tzcnt_u32(n0));
                isp = s0 ? int(_tzcnt_u32(s0)) : -1;
            } else {
                inl = 32 + int(_tzcnt_u32(n1));
                isp = s0 ? int(_tzcnt_u32(s0)) : 32 + int(_tzcnt_u32(s1));
            }
            if (__builtin_expect(isp < 0 || !shortShape(p, isp, inl, uint32_t(mn)), 0)) {
                return p;
            }
            int64_t v = adValCore(p, isp, inl, uint32_t(mn));
            writeI64Fast(v, op);
            p += inl + 1;
            t -= 1;
        }
        return p;
    }

'''
src = src.replace(anchor, SPEC + anchor, 1)

# ---- 3) dispatch in main: detect the shape from the first 64 lines ----
old = """    const char *p = iCursor;
    char *op = oCursor;
    while (t) {"""
assert old in src, "main loop"
new = """    // ---- shape detection: first 64 lines must be <=63 bytes with both tokens <=18 digits
    {
        const char *q = iCursor;
        size_t left = t < 64 ? t : 64;
        bool ok = true;
        for (size_t i = 0; i < left; ++i) {
            const char *e = q;
            while (*e != '\\n' && e - q < 63) ++e;
            if (e - q > 62) { ok = false; break; }
            const char *spc = q;
            while (spc < e && *spc != ' ') ++spc;
            if (spc == e) { ok = false; break; }
            int isp = int(spc - q), inl = int(e - q);
            int nega = (q[0] == '-'), negb = (q[isp + 1] == '-');
            int diga = isp - nega, digb = inl - isp - 1 - negb;
            if (diga < 1 || diga > 18 || digb < 1 || digb > 18) { ok = false; break; }
            q = e + 1;
        }
        if (ok) {
            const char *np = runShort(iCursor, t, oCursor);
            if (t == 0) {
                flushOutput();
                return 0;
            }
            iCursor = np;
        }
    }

    const char *p = iCursor;
    char *op = oCursor;
    while (t) {"""
src = src.replace(old, new, 1)
open(r"E:\lc_boost\work\adddec_v12.cpp", "w", encoding="latin-1").write(src)
print("v12 written", len(src))
