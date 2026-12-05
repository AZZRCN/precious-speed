"""v5 = v4 + pointwise_blk 向量化 (与纯 2 幂 pointwise 共用同一份 AVX2 代码, 已被隔离测试证明逐位相同)。
k=17/radix-3 路线实测更慢, 不并入。"""
src = open(r"E:\lc_boost\deliver\MUL_HEX_v4.cpp", encoding="utf-8").read()

old = """static void pointwise(cpx* F, cpx* G, u32 n) {
    const double nf = 1.0 / n, sf = nf * 0.25;"""
assert old in src
src = src.replace(old, """static void pointwise_scaled(cpx* F, cpx* G, u32 n, double nf) {
    const double sf = nf * 0.25;""", 1)

anchor = "static void pointwiseSq(cpx* F, u32 n) {"
assert anchor in src
src = src.replace(anchor, "static inline void pointwise(cpx* F, cpx* G, u32 n) { pointwise_scaled(F, G, n, 1.0 / (double)n); }\n" + anchor, 1)

start = src.index("    static void pointwise_blk(cpx* F, cpx* G, u32 n, double nf) {")
end = src.index("    // 跨块配对: A[p] (块 j) <-> B[q(p)] (块 R-j)")
src = src[:start] + "    // 向量化: 与纯 2 幂 pointwise 共用同一份 AVX2 实现 (逐位相同, 已用隔离测试验证)\n" \
                    "    static inline void pointwise_blk(cpx* F, cpx* G, u32 n, double nf) { pointwise_scaled(F, G, n, nf); }\n" + src[end:]

open(r"E:\lc_boost\work\v5.cpp", "w", encoding="utf-8").write(src)
print("wrote v5.cpp")
