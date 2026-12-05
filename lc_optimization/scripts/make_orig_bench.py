import re, sys
src = open(r"E:\precious_speed\BEST_20260913\ADD HEX.CPP", encoding="utf-8").read()

# 1. read loop -> copy from provided buffer
old_read = """    int len = 0;
    for (;;) {
        long r = read(0, inbuf + len, INCAP - len);
        if (r <= 0) break;
        len += (int)r;
    }"""
assert old_read in src, "read loop not found"
src = src.replace(old_read, "    int len = inlen;\n    memcpy(inbuf, srcbuf, len);")

# 2. main -> solve_orig
src = src.replace("int main() {", "static int solve_orig(const char* srcbuf, int inlen) {", 1)

# 3. final write loop -> return length
old_tail = """    long off = 0, n = out - outbuf;
    while (off < n) {
        long w = write(1, outbuf + off, n - off);
        if (w <= 0) break;
        off += w;
    }
    return 0;
}"""
assert old_tail in src, "tail not found"
src = src.replace(old_tail, "    return (int)(out - outbuf);\n}")

harness = r"""
#include <chrono>
#include <cstdio>
#include <cstdlib>
static char bench_in[12u << 20];
int main(int argc, char** argv) {
    FILE* f = fopen(argv[1], "rb");
    if (!f) return 2;
    size_t len = fread(bench_in, 1, sizeof(bench_in) - 8, f);
    fclose(f);
    int K = argc > 3 ? atoi(argv[3]) : 10;
    double best = 1e30; int olen = 0;
    for (int k = 0; k < K; ++k) {
        auto t0 = std::chrono::steady_clock::now();
        olen = solve_orig(bench_in, (int)len);
        auto t1 = std::chrono::steady_clock::now();
        double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
        if (ms < best) best = ms;
    }
    fprintf(stderr, "best=%.3f ms  out=%d bytes\n", best, olen);
    if (argc > 2) { FILE* g = fopen(argv[2], "wb"); fwrite(outbuf, 1, olen, g); fclose(g); }
    return 0;
}
"""
src = src + harness
open(r"E:\lc_boost\work\orig_bench.cpp", "w", encoding="utf-8").write(src)
print("written")
