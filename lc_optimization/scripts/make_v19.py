import sys
src = open(r"E:\lc_boost\work\addhex_v18.cpp", encoding="utf-8").read()
# keep the hot loop compact: long-line handling goes to a noinline helper
old = """        if (__builtin_expect(m0 == 0, 0)) {          // long line: single-pass general path
            out = emit_general(p, -1, out);
            p = g_next;
            continue;
        }"""
new = """        if (__builtin_expect(m0 == 0, 0)) {          // long line: single-pass general path
            out = long_line(p, out);
            p = g_next;
            continue;
        }"""
assert old in src
src = src.replace(old, new)
# declare helper before solve
src = src.replace("static inline char* solve(const char* in, char* out) {",
                  "static __attribute__((noinline)) char* long_line(const char* p, char* out) {\n"
                  "    return emit_general(p, -1, out);\n"
                  "}\n\nstatic inline char* solve(const char* in, char* out) {")
open(r"E:\lc_boost\work\addhex_v19.cpp", "w", encoding="utf-8").write(src)
print("v19 written")
