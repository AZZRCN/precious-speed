import sys
src = open(r"E:\lc_boost\work\addhex_v11z.cpp", encoding="utf-8").read()

# 1) emit_general: allow total < 0 (unknown line length) and record where the next line starts
old_sig = "static char* emit_general(const char* line, int total, char* out) {\n    const char* lend = line + total;"
new_sig = ("static const char* g_next = nullptr;\n"
           "static char* emit_general(const char* line, int total, char* out) {\n"
           "    const char* lend = total < 0 ? line + (1u << 28) : line + total;")
assert old_sig in src
src = src.replace(old_sig, new_sig)

# after parsing B we know the line end; record it
old_b = """    const char* b0 = p;
    int lb = tok_len(p);
"""
new_b = """    const char* b0 = p;
    int lb = tok_len(p);
    g_next = p + lb;
    while (*g_next && *g_next != '\\n') ++g_next;
    ++g_next;
"""
assert old_b in src
src = src.replace(old_b, new_b)

# 2) solve: when no newline in the first 32 bytes, skip the pre-scan entirely
old_scan = """        uint32_t m0 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNL));
        int inl;
        if (__builtin_expect(m0 != 0, 1)) {
            inl = (int)_tzcnt_u32(m0);
        } else {
            int n = 32;
            for (;;) {
                __m256i v = _mm256_loadu_si256((const __m256i*)(p + n));
                uint32_t m = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v, VNL));
                if (m) {
                    inl = n + (int)_tzcnt_u32(m);
                    break;
                }
                n += 32;
            }
        }"""
new_scan = """        uint32_t m0 = (uint32_t)_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNL));
        if (__builtin_expect(m0 == 0, 0)) {          // long line: single-pass general path
            out = emit_general(p, -1, out);
            p = g_next;
            continue;
        }
        int inl = (int)_tzcnt_u32(m0);"""
assert old_scan in src
src = src.replace(old_scan, new_scan)
open(r"E:\lc_boost\work\addhex_v18.cpp", "w", encoding="utf-8").write(src)
print("v18 written")
