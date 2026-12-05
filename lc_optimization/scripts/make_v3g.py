"""v3g = v3f + 输出指针改局部 (引用传递), 只把 write 循环做成 noinline; 修复小 case 回归."""
src = open(r"E:\lc_boost\work\v3f.cpp", encoding="utf-8").read()

start = src.index("static char* out = outbuf;")
end = src.index("#ifdef V16_SELFTEST")
new = r'''__attribute__((noinline)) static void owrite(const char* p, long n) {
    long off = 0;
    while (off < n) {
        long w = write(1, p + off, n - off);
        if (w <= 0) break;
        off += w;
    }
}
static inline void oflush(char*& out) { owrite(outbuf, out - outbuf); out = outbuf; }
static inline char* ores(char*& out, int need) {
    if (out + need > outbuf + OUTCAP) oflush(out);
    return out;
}
static inline void emit(char*& out, const u64* R, int n, int neg) {
    while (n > 1 && R[n - 1] == 0) --n;
    if (n <= 0 || (n == 1 && R[0] == 0)) { char* o = ores(out, 2); *o++ = '0'; *o++ = '\n'; out = o; return; }
    if (neg) { char* o = ores(out, 1); *o++ = '-'; out = o; }
    u64 top = R[n - 1];
    int d = 16 - (int)(_lzcnt_u64(top) >> 2);
    char tmp[16];
    hex16_store(top << (64 - 4 * d), tmp);
    char* o = ores(out, d + 1);
    for (int q = 0; q < d; ++q) o[q] = tmp[q];
    out = o + d;
    for (int c = n - 2; c >= 0; --c) {
        o = ores(out, 16);
        hex16_store(R[c], o);
        out = o + 16;
    }
    o = ores(out, 1);
    *o++ = '\n';
    out = o;
}

'''
src = src[:start] + new + src[end:]

# main: 恢复局部 out
src = src.replace("    alignas(64) char tmp[96];",
                  "    alignas(64) char tmp[96];\n    char* out = outbuf;", 1)

# 调用点
src = src.replace("emit(Rr, ma + mb, neg);", "emit(out, Rr, ma + mb, neg);", 1)
src = src.replace("char* o = ores(2); *o++ = '0'; *o++ = '\\n'; out = o; continue; }",
                  "char* o = ores(out, 2); *o++ = '0'; *o++ = '\\n'; out = o; continue; }", 1)
src = src.replace("if ((na == 1 && A[0] == 0) || (nb == 1 && B[0] == 0)) { char* o = ores(2);",
                  "if ((na == 1 && A[0] == 0) || (nb == 1 && B[0] == 0)) { char* o = ores(out, 2);", 1)
src = src.replace("char* o = ores(total + 2 + neg);", "char* o = ores(out, total + 2 + neg);", 1)
src = src.replace("    oflush();\n    return 0;", "    oflush(out);\n    return 0;", 1)

open(r"E:\lc_boost\work\v3g.cpp", "w", encoding="utf-8").write(src)
print("wrote v3g.cpp")
