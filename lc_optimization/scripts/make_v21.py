import sys
src = open(r"E:\lc_boost\work\addhex_v18.cpp", encoding="utf-8").read()

# local output pointer we can shift for 4K-aliasing avoidance
src = src.replace("""    char* end = solve(in, outbuf_);""",
"""    char* ob = outbuf_;
#if defined(__linux__)
    ob += ((uintptr_t)in + 2048 - (uintptr_t)ob) & 4095u;
#endif
    char* end = solve(in, ob);""")
src = src.replace("""    size_t n = (size_t)(end - outbuf_), off = 0;
    while (off < n) {
        ssize_t w = write(1, outbuf_ + off, n - off);""",
"""    size_t n = (size_t)(end - ob), off = 0;
    while (off < n) {
        ssize_t w = write(1, ob + off, n - off);""")

# software prefetch in the hot loop
src = src.replace("        __m256i v0 = _mm256_loadu_si256((const __m256i*)p);",
                  "        __builtin_prefetch(p + PF_DIST, 0, 0);\n        __m256i v0 = _mm256_loadu_si256((const __m256i*)p);", 1)
src = src.replace("}  // namespace", "#ifndef PF_DIST\n#define PF_DIST 512\n#endif\n\n}  // namespace", 1)
open(r"E:\lc_boost\work\addhex_v21.cpp", "w", encoding="utf-8").write(src)
print("v21 written")
