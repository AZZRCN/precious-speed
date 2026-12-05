src = open(r"E:\lc_boost\work\addhex_v25.cpp", encoding="utf-8").read()
old = """        uint32_t msp = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VSP));
        uint32_t m0 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNL));
        if (__builtin_expect(m0 == 0, 0)) {          // long line: single-pass general path
            out = emit_general(p, -1, out);
            p = g_next;
            continue;
        }
        int inl = (int)_tzcnt_u32(m0);
        out = emit_case(p, inl, msp ? (int)_tzcnt_u32(msp) : -1, out);
        p += inl + 1;"""
new = """        uint32_t msp = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VSP));
        uint64_t mnl = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNL));
        if (__builtin_expect(mnl == 0, 0)) {         // long line: single-pass general path
            out = long_line(p, out);
            p = g_next;
            continue;
        }
        if (__builtin_expect((mnl & (mnl - 1)) != 0, 1)) {
            // two lines end inside the 64-byte window -> decouple both cases
            __m256i v1 = _mm256_loadu_si256((const __m256i*)(p + 32));
            mnl |= (uint64_t)(uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNL)) << 32;
            uint64_t msp64 = (uint64_t)msp | ((uint64_t)(uint32_t)_mm256_movemask_epi8(
                                  _mm256_cmpeq_epi8(v1, VSP)) << 32);
            if (__builtin_expect((mnl & (mnl - 1)) != 0, 1)) {
                int e1 = (int)_tzcnt_u64(mnl);
                int e2 = (int)_tzcnt_u64(mnl & (mnl - 1));
                uint64_t sp1 = msp64 & (~0ULL >> (63 - e1));
                uint64_t sp2 = msp64 >> (e1 + 1);
                out = emit_case(p, e1, sp1 ? (int)_tzcnt_u64(sp1) : -1, out);
                out = emit_case(p + e1 + 1, e2 - e1 - 1, sp2 ? (int)_tzcnt_u64(sp2) : -1, out);
                p += e2 + 1;
                continue;
            }
        }
        int inl = (int)_tzcnt_u64(mnl);
        out = emit_case(p, inl, msp ? (int)_tzcnt_u32(msp) : -1, out);
        p += inl + 1;"""
assert old in src
open(r"E:\lc_boost\work\addhex_v28.cpp","w",encoding="utf-8").write(src.replace(old, new))
print("v28 written")
