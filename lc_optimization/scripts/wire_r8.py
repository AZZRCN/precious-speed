"""v7: radix-8 接进 path-2 (仅 ts = 8^m 或 8^m·2 且 ts>4096), 该路径关 zero-hi; 23 点 AC + cycles。"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
src = open(r"E:\lc_boost\work\v7.cpp", encoding="utf-8").read()

# ---- r8_ok 判定 + 接进 path-2 ----
anchor = "    const bool same = a && b && (a == b) && (na == nb);"
assert anchor in src
helper = """    // radix-8 只对 ts = 8^m 或 8^m*2 (且 ts>4096) 启用; 其它 size 一律 radix-4。
    // 原因: q=2 那一层的 twiddle 索引尚未修正(见 notes §48), 而 8^m/8^m*2 的递归
    // 只会出现 q>=8 或 n<=2, 不会出现 q=2。绑定点 ts=524288=8^6*2、large_small ts=262144=8^6 都在此列。
    static inline bool r8_ok(u32 n) {
        if (n <= 4096) return false;
        u32 t = n;
        while ((t & 7u) == 0) t >>= 3;
        return t == 1u || t == 2u;
    }
"""
src = src.replace(anchor, helper + anchor, 1)

old = "    const bool deep = (path == 2) && ts > (1u << FFT_LEAF_LOG);"
assert old in src
src = src.replace(old, "    const bool deep = (path == 2) && ts > (1u << FFT_LEAF_LOG) && !r8_ok(ts);", 1)

# 注意: deep 在 r8_ok 之前算? 检查顺序
i_deep = src.index("const bool deep =")
i_r8 = src.index("static inline bool r8_ok")
assert i_r8 < i_deep, "r8_ok 必须在 deep 之前定义"

old2 = """    } else {
        // ---- 纯 2 幂路径 (原 v13, 含 zero-hi 优化) ----
        fft::resize(ts);
        if (hiA) fft::difRecZeroHi((fft::cpx*)FB, ts); else fft::difRec((fft::cpx*)FB, ts, 0);
        if (same) {
            fft::pointwiseSq((fft::cpx*)FB, ts);
        } else {
            if (hiB) fft::difRecZeroHi((fft::cpx*)GB, ts); else fft::difRec((fft::cpx*)GB, ts, 0);
            fft::pointwise((fft::cpx*)FB, (fft::cpx*)GB, ts);
        }
        fft::ditRec((fft::cpx*)FB, ts, 0);
    }"""
assert old2 in src
new2 = """    } else if (r8_ok(ts)) {
        // ---- radix-8 路径 (ts = 8^m / 8^m*2, 不支持 zero-hi) ----
        fft::resize(ts);
        fft::difRec8((fft::cpx*)FB, ts, 0);
        if (same) {
            fft::pointwiseSq((fft::cpx*)FB, ts);
        } else {
            fft::difRec8((fft::cpx*)GB, ts, 0);
            fft::pointwise((fft::cpx*)FB, (fft::cpx*)GB, ts);
        }
        fft::ditRec8((fft::cpx*)FB, ts, 0);
    } else {
        // ---- 纯 2 幂路径 radix-4 (原 v13, 含 zero-hi 优化) ----
        fft::resize(ts);
        if (hiA) fft::difRecZeroHi((fft::cpx*)FB, ts); else fft::difRec((fft::cpx*)FB, ts, 0);
        if (same) {
            fft::pointwiseSq((fft::cpx*)FB, ts);
        } else {
            if (hiB) fft::difRecZeroHi((fft::cpx*)GB, ts); else fft::difRec((fft::cpx*)GB, ts, 0);
            fft::pointwise((fft::cpx*)FB, (fft::cpx*)GB, ts);
        }
        fft::ditRec((fft::cpx*)FB, ts, 0);
    }"""
src = src.replace(old2, new2, 1)
open(r"E:\lc_boost\work\v7.cpp", "w", encoding="utf-8").write(src)
print("wired r8 into path-2")

mh.build(c, r"E:\lc_boost\work\v7.cpp", "v7")
mh.check(c, "v7")
for case in ["fft_killer_00", "max_max_00", "large_small_00"]:
    a = mh.measure(c, "deliver_v6", case, 3).get("cycles", 0)
    b = mh.measure(c, "v7", case, 3).get("cycles", 0)
    print(f"{case:16s} v6={a/1e6:7.2f}M  v7={b/1e6:7.2f}M  {((b-a)/a*100 if a else 0):+6.2f}%")
c.close()
