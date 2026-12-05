import sys
src = open(r"E:\lc_boost\work\addhex_v22.cpp", encoding="utf-8").read()

# shrink output working set: 256 KiB buffer, flush when nearly full
src = src.replace("alignas(1 << 21) static char outbuf_[OUTCAP + PAD];",
                  "alignas(1 << 21) static char outbuf_[1 << 21];\nstatic char* g_ob = outbuf_;\nstatic inline void flush_ob(char*& o) {\n    size_t n = (size_t)(o - g_ob), off = 0;\n    while (off < n) { ssize_t w = write(1, g_ob + off, n - off); if (w <= 0) break; off += (size_t)w; }\n    o = g_ob;\n}")

# inside solve: after each case, flush if close to the end of the 2MiB buffer
src = src.replace("""        out = emit_case(p, inl, msp ? (int)_tzcnt_u32(msp) : -1, out);
        p += inl + 1;""",
"""        out = emit_case(p, inl, msp ? (int)_tzcnt_u32(msp) : -1, out);
        p += inl + 1;
        if (__builtin_expect(out > g_ob + (1 << 21) - 256, 0)) flush_ob(out);""")
src = src.replace("""            out = emit_general(p, -1, out);
            p = g_next;
            continue;""",
"""            out = emit_general(p, -1, out);
            p = g_next;
            if (__builtin_expect(out > g_ob + (1 << 21) - 256, 0)) flush_ob(out);
            continue;""")

# main: use g_ob, final flush instead of one big write
src = src.replace("    char* ob = outbuf_;", "    char* ob = outbuf_;\n    g_ob = ob;")
src = src.replace("""    size_t n = (size_t)(end - ob), off = 0;
    while (off < n) {
        ssize_t w = write(1, ob + off, n - off);
        if (w <= 0) break;
        off += (size_t)w;
    }""",
"""    flush_ob(end);""")
open(r"E:\lc_boost\work\addhex_v24.cpp","w",encoding="utf-8").write(src)
print("v24 written")
