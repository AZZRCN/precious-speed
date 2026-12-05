# -*- coding: utf-8 -*-
"""v11a: make the formatter an out-of-line function (4 register params) to cap the
number of simultaneously live values in the two-case batch."""
src = open(r"E:\lc_boost\work\adddec_v10.cpp", encoding="latin-1").read()

# 1) fmtAt: always_inline -> noinline, returns void (caller already knows the length)
old = "    // write the 20-byte image at `op`; uv/neg/d already known.  returns bytes written.\n    __attribute__((always_inline)) static inline uint32_t fmtAt(uint64_t uv, uint32_t neg, uint32_t d, char *op) {"
assert old in src, "fmtAt head"
src = src.replace(old, "    // out-of-line: caps live values at the call boundary (4 register params)\n    __attribute__((noinline)) static void fmtOut(uint64_t uv, uint32_t neg, uint32_t d, char *op) {", 1)

old = """        std::memcpy(op, sc + 20 - d - neg, 32);
        return d + neg + 1;
    }"""
assert old in src, "fmtAt tail"
src = src.replace(old, """        std::memcpy(op, sc + 20 - d - neg, 32);
    }""", 1)

# 2) callers
src = src.replace("        op += fmtAt(uv, neg, d, op);",
                  "        fmtOut(uv, neg, d, op);\n        op += d + neg + 1;")
src = src.replace("""                        fmtAt(uv1, n1, d1, op);
                        fmtAt(uv2, n2, d2, op + l1);""",
                  """                        fmtOut(uv1, n1, d1, op);
                        fmtOut(uv2, n2, d2, op + l1);""")
open(r"E:\lc_boost\work\adddec_v11a.cpp", "w", encoding="latin-1").write(src)
print("v11a written, fmtAt left:", src.count("fmtAt"))

# v11b: single-case only (disable the batch)
old2 = "        if (__builtin_expect(n0 != 0, 1) && t >= 2) {"
assert old2 in src, "batch cond"
srcb = src.replace(old2, "        if (false) {", 1)
open(r"E:\lc_boost\work\adddec_v11b.cpp", "w", encoding="latin-1").write(srcb)
print("v11b written")
