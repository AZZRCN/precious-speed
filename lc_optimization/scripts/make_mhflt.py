src = open(r"E:\lc_boost\deliver\MUL_HEX_v2.cpp", encoding="utf-8").read()

src = src.replace('#include <cstring>',
                  '#include <cstring>\n#include <cstdio>\n#include <sys/resource.h>', 1)

helper = r'''
static long g_fl = 0;
static inline void mark(const char* tag) {
    struct rusage ru; getrusage(RUSAGE_SELF, &ru);
    long rss = 0;
    FILE* f = fopen("/proc/self/statm", "r");
    long a = 0, b2 = 0;
    if (f) { if (fscanf(f, "%ld %ld", &a, &b2) == 2) rss = b2 * 4; fclose(f); }
    fprintf(stderr, "[flt] %-12s cum=%ld (+%ld) rssKB=%ld\n", tag, ru.ru_minflt, ru.ru_minflt - g_fl, rss);
    g_fl = ru.ru_minflt;
}
'''
src = src.replace("// ============================ hex I/O ============================",
                  helper + "\n// ============================ hex I/O ============================", 1)

for anchor, tag in [
    ("    while (*p < '0') ++p;", "io"),
    ("        int na = parse_limbs(a0, la, A);", "split-pre"),
    ("        const u64 *pa = A, *pb = B;", "parse"),
    ("        out = emit(out, Rr, ma + mb, neg);", "mul"),
]:
    assert anchor in src, anchor
    src = src.replace(anchor, f'    mark("{tag}");\n' + anchor, 1)

# marks inside mul_fft
for anchor, tag in [
    ("    const bool same = (a == b) && (na == nb);", "fft-enter"),
    ("    // ---- 混合 radix 路径", "after-split"),
    ("    merge_b2(c, FB, u, k);", "after-inv"),
]:
    assert anchor in src, anchor
    src = src.replace(anchor, f'    mark("{tag}");\n' + anchor, 1)

anchor6 = "    long off = 0, n = out - outbuf;"
src = src.replace(anchor6, '    mark("emit");\n' + anchor6, 1)
src = src.replace("    return 0;\n}", '    mark("write");\n    return 0;\n}', 1)

open(r"E:\lc_boost\work\mhflt.cpp", "w", encoding="utf-8").write(src)
print("wrote mhflt.cpp")
