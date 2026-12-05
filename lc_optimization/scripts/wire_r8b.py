"""v7 接线 + 23 点 AC + cycles (用精确文本匹配)。"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
src = open(r"E:\lc_boost\work\v7.cpp", encoding="utf-8").read()

# 1) r8_ok: 插到 mul_fft 定义之前
anchor = "static void mul_fft(const u64* a, int na, const u64* b, int nb, u64* c) {"
assert anchor in src
helper = """// radix-8 只对 ts = 8^m 或 8^m*2 (且 ts>4096) 启用; 其它 size 一律 radix-4。
// 理由: q==2 那一层的 twiddle 索引尚未修正 (notes §48), 而 8^m / 8^m*2 的递归只出现
// q>=8 或 n<=2, 不会出现 q==2。绑定点 ts=524288=8^6*2、large_small ts=262144=8^6 都在此列。
static inline bool r8_ok(u32 n) {
    if (n <= 4096) return false;
    u32 t = n;
    while ((t & 7u) == 0) t >>= 3;
    return t == 1u || t == 2u;
}
"""
src = src.replace(anchor, helper + anchor, 1)

# 2) deep 关掉 r8 路径的 zero-hi
old = "    const bool deep = (path == 2) && ts > (1u << FFT_LEAF_LOG);"
assert old in src
src = src.replace(old, "    const bool deep = (path == 2) && ts > (1u << FFT_LEAF_LOG) && !r8_ok(ts);", 1)

# 3) path-2 分支: 前面插 radix-8 分支
old2 = """        // ---- 纯 2 幂路径 (原 v13, 含 zero-hi 优化) ----
        fft::resize(ts);"""
assert old2 in src
new2 = """        // ---- radix-8 路径 (只覆盖 ts=8^m / 8^m*2, 且不支持 zero-hi) ----
        if (r8_ok(ts)) {
            fft::resize(ts);
            fft::difRec8((fft::cpx*)FB, ts, 0);
            if (same) {
                fft::pointwiseSq((fft::cpx*)FB, ts);
            } else {
                fft::difRec8((fft::cpx*)GB, ts, 0);
                fft::pointwise((fft::cpx*)FB, (fft::cpx*)GB, ts);
            }
            fft::ditRec8((fft::cpx*)FB, ts, 0);
            merge_b2(c, FB, u, k);
            return;
        }
        // ---- 纯 2 幂路径 radix-4 (原 v13, 含 zero-hi 优化) ----
        fft::resize(ts);"""
src = src.replace(old2, new2, 1)
open(r"E:\lc_boost\work\v7.cpp", "w", encoding="utf-8").write(src)
print("wired")

mh.build(c, r"E:\lc_boost\work\v7.cpp", "v7")
mh.check(c, "v7")
for case in ["fft_killer_00", "max_max_00", "large_small_00"]:
    a = mh.measure(c, "deliver_v6", case, 3).get("cycles", 0)
    b = mh.measure(c, "v7", case, 3).get("cycles", 0)
    print(f"{case:16s} v6={a/1e6:7.2f}M  v7={b/1e6:7.2f}M  {((b-a)/a*100 if a else 0):+6.2f}%")
c.close()
