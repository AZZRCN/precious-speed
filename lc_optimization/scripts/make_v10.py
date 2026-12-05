"""v5 = v4 + 大改:
  A) k=17 平衡 digit (u>61440 时) -> lm 从 2^20 降到 3*2^18 = 786432, 走已有 radix-3 路径
  B) split_bal17: 128-bit 窗口一次取 3 个 digit (3*17=51<=64), 平衡转换的内联借位链
  C) merge17: 生成器展开 (64 digit = 1088 bit = 17 limb, 全常量移位)
  D) pointwise_blk 向量化 (与纯 2 幂 pointwise 共用同一份 AVX2 代码)
精度: 平衡 digit 把系数幅值降到 ~1/2.3, 必须实测 maxfrac。
"""
src = open(r"E:\lc_boost\deliver\MUL_HEX_v4.cpp", encoding="utf-8").read()

# ---------- D) pointwise / pointwise_blk 共用向量化实现 ----------
old = """static void pointwise(cpx* F, cpx* G, u32 n) {
    const double nf = 1.0 / n, sf = nf * 0.25;"""
assert old in src
src = src.replace(old, """static void pointwise_scaled(cpx* F, cpx* G, u32 n, double nf) {
    const double sf = nf * 0.25;""", 1)
# 把 pointwise 的调用点改成 pointwise_scaled(..., 1/n)
anchor = "static void pointwiseSq(cpx* F, u32 n) {"
assert anchor in src
src = src.replace(anchor, "static inline void pointwise(cpx* F, cpx* G, u32 n) { pointwise_scaled(F, G, n, 1.0 / (double)n); }\n" + anchor, 1)

# 删掉标量版 pointwise_blk, 换成对 pointwise_scaled 的转调
start = src.index("    static void pointwise_blk(cpx* F, cpx* G, u32 n, double nf) {")
end = src.index("    // 跨块配对: A[p] (块 j) <-> B[q(p)] (块 R-j)")
src = src[:start] + "    static inline void pointwise_blk(cpx* F, cpx* G, u32 n, double nf) { pointwise_scaled(F, G, n, nf); }\n" + src[end:]

# ---------- B) split_bal17 ----------
anchor = "// k=14: 32 个 digit"
assert anchor in src
split17 = r'''// k=17 平衡 digit 提取: 3 个 digit 共 51 bit, 一次 128-bit 窗口取出。
// 平衡 (centered) 表示: d in [0,2^17) -> d' in [-2^16,2^16), 借位向高位传播;
// 数值完全不变 (所以卷积系数与原来逐位相同), 但 FFT 输入/中间值幅值大幅下降 -> 精度更好。
// 最后一个 digit 不中心化 (否则会多出一个 digit, 且幅值影响可忽略)。
static size_t split_bal17(const u64* src, double* g, size_t n, size_t zlim) {
    const size_t total = ((n << 6) + 16) / 17;
    const u64 MASK = 0x1FFFF;
    size_t j = 0;
    int carry = 0;
    for (; j + 3 < total; j += 3) {   // 最后一个 digit 必须走标量尾 (不中心化)
        const size_t b = j * 17, li = b >> 6;
        const u32 sh = (u32)(b & 63);
        const u64 w0 = src[li], w1 = (li + 1 < n) ? src[li + 1] : 0;
        const u64 lo = (u64)((((u128)w1 << 64) | w0) >> sh);
        int d0 = (int)(lo & MASK), d1 = (int)((lo >> 17) & MASK), d2 = (int)((lo >> 34) & MASK);
        // 无分支: 随机 digit 下 d>=2^16 是 50% 概率, 分支版会每 digit 失败一次
        d0 += carry; carry = (d0 >= 65536); d0 -= carry << 17; g[j] = (double)d0;
        d1 += carry; carry = (d1 >= 65536); d1 -= carry << 17; g[j + 1] = (double)d1;
        d2 += carry; carry = (d2 >= 65536); d2 -= carry << 17; g[j + 2] = (double)d2;
    }
    for (; j < total; ++j) {   // 最后 1~2 个 digit
        const size_t b = j * 17, li = b >> 6;
        const u32 sh = (u32)(b & 63);
        u64 v = (li < n) ? (src[li] >> sh) : 0;
        if (sh && li + 1 < n) v |= src[li + 1] << (64 - sh);
        int d = (int)(v & MASK) + carry;
        if (j + 1 == total) { g[j] = (double)d; }
        else { carry = (d >= 65536); g[j] = (double)(d - (carry << 17)); }
    }
    if (zlim > total) std::memset(g + total, 0, (zlim - total) * 8);
    return total;
}

'''
src = src.replace(anchor, split17 + anchor, 1)

# ---------- C) merge17 (生成展开代码) ----------
K, G, L = 17, 64, 17
lines, t, flushes, limb = [], 0, 0, 0
for t in range(G):
    off = K * t - 64 * flushes
    assert 0 <= off < 64, (t, off)
    lines.append(f"            a += (__int128)DL2({t}) << {off};")
    if K * t + K - 64 * flushes >= 64:
        lines.append(f"            f[i + {limb}] = (u64)a; a >>= 64;")
        limb += 1
        flushes += 1
assert limb == L and K * G - 64 * flushes == 0, (limb, flushes)
body = "\n".join(lines)
merge17 = """// k=17: 64 个 digit = 1088 bit = 正好 17 个 limb; 同样的常量移位展开。
// 平衡 digit 会让卷积系数出现负值 (借位重分配, 数值不变),
// 所以这里必须用有符号 128 位累加器 + 符号扩展, >>64 要是算术移位。
#define DL2(t) ((long long)(g[j + (t)] + (g[j + (t)] >= 0 ? 0.5 : -0.5)))
static void merge17(u64* f, const double* g, size_t n) {
    size_t i = 0, j = 0;
    __int128 a = 0;
    for (; i + 17 <= n; i += 17, j += 64) {
__BODY__
    }
    if (i == n) return;
    int w = 0;
    __int128 tmp = a;
    for (; i < n; ++i) {
        while (w < 64) {
            double v = g[j++];
            tmp += (__int128)(long long)(v + (v >= 0 ? 0.5 : -0.5)) << w;
            w += 17;
        }
        f[i] = (u64)tmp;
        tmp >>= 64, w -= 64;
    }
}
#undef DL2
""".replace("__BODY__", body)
anchor = "static void merge_b2(u64* f, const double* g, size_t n, int k) {"
assert anchor in src
src = src.replace(anchor, merge17 + anchor, 1)
src = src.replace("    if (k == 14) { merge14(f, g, n); return; }",
                  "    if (k == 14) { merge14(f, g, n); return; }\n    if (k == 17) { merge17(f, g, n); return; }", 1)

# ---------- A) k 选择 + split 派发 ----------
old = "    const int k = pick_k(u);"
assert old in src
src = src.replace(old, """    // u > 61440: 用平衡 17-bit digit。c = u*64/17 更小 -> 常常能落进 3*2^18 档
    // (fft_killer: lm 2^20 -> 786432, -25% 点数), 且 digit 数少 18%。
    // u <= 61440 保持原 pick_k (小 case 的 lm 已经是下限, 换 k 只会变慢)。
    const int k = (u > 61440) ? 17 : pick_k(u);""", 1)
old = "    const size_t ta = split_b2(a, FB, na, k, deep ? half : lm);"
assert old in src
src = src.replace(old, "    const size_t ta = (k == 17) ? split_bal17(a, FB, na, deep ? half : lm)\n"
                       "                             : split_b2(a, FB, na, k, deep ? half : lm);", 1)
old = "        tb = split_b2(b, GB, nb, k, deep ? half : lm);"
assert old in src
src = src.replace(old, "        tb = (k == 17) ? split_bal17(b, GB, nb, deep ? half : lm)\n"
                       "                       : split_b2(b, GB, nb, k, deep ? half : lm);", 1)

open(r"E:\lc_boost\work\v10.cpp", "w", encoding="utf-8").write(src)
print("wrote v10.cpp  (merge17 body lines:", len(lines), ")")
