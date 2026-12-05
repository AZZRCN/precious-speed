"""v3c = v3b + (1) A/B 合进同一个 2 MiB 块 (少清零 2 MiB); (2) 输出改 64 KiB 环形缓冲逐段 write."""
src = open(r"E:\lc_boost\work\v3b.cpp", encoding="utf-8").read()

# (1) A/B/Rr 布局
old = """alignas(HP) static u64 A[262144], B[262144], Rr[262144];"""
assert old in src
new = """// A/B 各 800 KiB, 合进同一个 2 MiB 大页块 -> 只清零 2 MiB (原来两个 2 MiB);
// Rr 1.6 MiB 单独一个 2 MiB 块。
static constexpr int ABSTRIDE = 131072;   // 1 MiB = 131072 u64
alignas(HP) static u64 AB[2 * ABSTRIDE];
alignas(HP) static u64 Rr[262144];
static u64* const A = AB;
static u64* const B = AB + ABSTRIDE;"""
src = src.replace(old, new, 1)
src = src.replace("    hugify(A, sizeof A);\n    hugify(B, sizeof B);",
                  "    hugify(AB, sizeof AB);", 1)

# (2) 输出缓冲
old = "static constexpr int OUTCAP = 10 << 20;"
assert old in src
src = src.replace(old, "static constexpr int OUTCAP = 1 << 16;   // 64 KiB 环形输出缓冲", 1)

old = "alignas(HP) static char outbuf[OUTCAP + 256];"
assert old in src
src = src.replace(old, "alignas(64) static char outbuf[OUTCAP + 512];", 1)

src = src.replace("    hugify(outbuf, sizeof outbuf);\n", "", 1)

# emit -> 带 flush 的版本
old_emit = src[src.index("static inline char* emit(char* out, const u64* R, int n, int neg) {"):
              src.index("#ifdef V16_SELFTEST")]
new_emit = """static char* out = outbuf;
static inline void oflush() {
    long n = out - outbuf, off = 0;
    while (off < n) { long w = write(1, outbuf + off, n - off); if (w <= 0) break; off += w; }
    out = outbuf;
}
static inline char* ores(int need) {
    if (out + need > outbuf + OUTCAP) oflush();
    return out;
}
static inline void emit(const u64* R, int n, int neg) {
    while (n > 1 && R[n - 1] == 0) --n;
    if (n <= 0 || (n == 1 && R[0] == 0)) { char* o = ores(2); *o++ = '0'; *o++ = '\\n'; out = o; return; }
    if (neg) { char* o = ores(1); *o++ = '-'; out = o; }
    u64 top = R[n - 1];
    int d = 16 - (int)(_lzcnt_u64(top) >> 2);
    char tmp[16];
    hex16_store(top << (64 - 4 * d), tmp);
    char* o = ores(d + 1);
    for (int q = 0; q < d; ++q) o[q] = tmp[q];
    out = o + d;
    for (int c = n - 2; c >= 0; --c) {
        o = ores(16);
        hex16_store(R[c], o);
        out = o + 16;
    }
    o = ores(1);
    *o++ = '\\n';
    out = o;
}

"""
src = src.replace(old_emit, new_emit, 1)

# main 里原来的局部 out 会遮蔽全局 out, 去掉
src = src.replace("    char* out = outbuf;\n", "", 1)

# call sites: emit(...) -> emit(Rr, ...)
src = src.replace("out = emit(out, Rr, ma + mb, neg);", "emit(Rr, ma + mb, neg);", 1)

# 小快路径里的 *out++ 写 -> 带 ores 的写
old_small = """            int n = 4;
            while (n > 1 && r[n - 1] == 0) --n;
            if (n == 1 && r[0] == 0) { *out++ = '0'; *out++ = '\\n'; continue; }
            *out = '-'; out += neg;
            u64 top = r[n - 1];
            int d = 16 - (int)(_lzcnt_u64(top) >> 2);
            int total = d + ((n - 1) << 4);
            // 右对齐到 tmp[64]，一次 64B 拷贝
            char* w = tmp + 64 - ((size_t)n << 4);
            for (int c = n - 1; c >= 0; --c) { hex16_store(r[c], w); w += 16; }
            const char* src = tmp + 64 - total;
            _mm256_storeu_si256((__m256i*)out, _mm256_loadu_si256((const __m256i*)src));
            _mm256_storeu_si256((__m256i*)(out + 32), _mm256_loadu_si256((const __m256i*)(src + 32)));
            out += total;
            *out++ = '\\n';
            continue;"""
assert old_small in src
new_small = """            int n = 4;
            while (n > 1 && r[n - 1] == 0) --n;
            if (n == 1 && r[0] == 0) { char* o = ores(2); *o++ = '0'; *o++ = '\\n'; out = o; continue; }
            u64 top = r[n - 1];
            int d = 16 - (int)(_lzcnt_u64(top) >> 2);
            int total = d + ((n - 1) << 4);
            // 右对齐到 tmp[64]，一次 64B 拷贝
            char* w = tmp + 64 - ((size_t)n << 4);
            for (int c = n - 1; c >= 0; --c) { hex16_store(r[c], w); w += 16; }
            const char* src = tmp + 64 - total;
            char* o = ores(total + 2 + neg);
            o += neg;
            if (neg) o[-1] = '-';
            _mm256_storeu_si256((__m256i*)o, _mm256_loadu_si256((const __m256i*)src));
            _mm256_storeu_si256((__m256i*)(o + 32), _mm256_loadu_si256((const __m256i*)(src + 32)));
            o += total;
            *o++ = '\\n';
            out = o;
            continue;"""
src = src.replace(old_small, new_small, 1)

# 通用路径的 zero 输出
src = src.replace("if ((na == 1 && A[0] == 0) || (nb == 1 && B[0] == 0)) { *out++ = '0'; *out++ = '\\n'; continue; }",
                  "if ((na == 1 && A[0] == 0) || (nb == 1 && B[0] == 0)) { char* o = ores(2); *o++ = '0'; *o++ = '\\n'; out = o; continue; }", 1)

# 末尾 write 循环 -> oflush
old_tail = """    long off = 0, n = out - outbuf;
    while (off < n) {
        long w = write(1, outbuf + off, n - off);
        if (w <= 0) break;
        off += w;
    }
    return 0;"""
assert old_tail in src
src = src.replace(old_tail, "    oflush();\n    return 0;", 1)

open(r"E:\lc_boost\work\v3c.cpp", "w", encoding="utf-8").write(src)
print("wrote v3c.cpp")
