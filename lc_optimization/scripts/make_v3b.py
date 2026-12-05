"""v3b2 = v3a + k=14 专用 merge: 32 digits = 448 bit = 7 limbs, 全部常量移位, 无 128 位变量移位链.

正确性依据: 旧实现的语义就是 "把系数 g[j] 放到绝对比特位 14j, 每 64 bit 冲刷一个 limb",
所以只要 (digit, 位移) 序列相同, 结果逐位相同; 位移在 32-digit 周期里是编译期常量。
"""

# 生成 7 段 (flush 点) 的展开代码
groups = [5, 5, 4, 5, 4, 5, 4]  # digits per flush group, sum = 32
lines = []
t = 0
flushes = 0
for gi, cnt in enumerate(groups):
    for _ in range(cnt):
        sh = 14 * t - 64 * flushes
        assert 0 <= sh < 64, (t, sh)
        lines.append(f"            a += (u128)DL({t}) << {sh};")
        t += 1
    lines.append(f"            f[i + {gi}] = (u64)a; a >>= 64;")
    flushes += 1
assert t == 32 and flushes == 7
body = "\n".join(lines)

new = """// k=14: 32 个 digit = 448 bit = 正好 7 个 limb; 每个 digit 的落点是编译期常量,
// 因此整段可以完全展开成 "u128 累加 + 常量移位", 不再有 128 位变量移位链
// (旧实现里 shld/test/cmovne/adc 占了 main 指令的 ~40%)。
#define DL(t) ((u64)(int64_t)(g[j + (t)] + 0.5))
static void merge14(u64* f, const double* g, size_t n) {
    size_t i = 0, j = 0;
    u128 a = 0;   // 进位必须跨周期保留: 系数可达 2^48, 超出 448 bit 的部分是下一周期的低位
    for (; i + 7 <= n; i += 7, j += 32) {
__BODY__
    }
    if (i == n) return;
    int w = 0;
    u128 tmp = a;
    for (; i < n; ++i) {
        while (w < 64) { tmp += (u128)(u64)(int64_t)(g[j++] + 0.5) << w; w += 14; }
        f[i] = (u64)tmp;
        tmp >>= 64, w -= 64;
    }
}
#undef DL
static void merge_b2(u64* f, const double* g, size_t n, int k) {
    if (k == 14) { merge14(f, g, n); return; }
    size_t i = 0, j = 0;
    int w = 0;
    u128 tmp = 0;
    while (i < n) {
        while (w < 64) { tmp += (u128)(u64)(int64_t)(g[j++] + 0.5) << w; w += k; }
        f[i++] = (u64)tmp;
        tmp >>= 64, w -= 64;
    }
}""".replace("__BODY__", body)

src = open(r"E:\lc_boost\work\v3a.cpp", encoding="utf-8").read()
old = """static void merge_b2(u64* f, const double* g, size_t n, int k) {
    size_t i = 0, j = 0;
    int w = 0;
    u128 tmp = 0;
    while (i < n) {
        while (w < 64) { tmp += (u128)(u64)(int64_t)(g[j++] + 0.5) << w; w += k; }
        f[i++] = (u64)tmp;
        tmp >>= 64, w -= 64;
    }
}"""
assert old in src
src = src.replace(old, new, 1)
open(r"E:\lc_boost\work\v3b.cpp", "w", encoding="utf-8").write(src)
print("wrote v3b.cpp")
