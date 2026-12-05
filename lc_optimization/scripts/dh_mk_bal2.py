import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, measure, show, R

import importlib.util
spec = importlib.util.spec_from_file_location("mk", r"E:\lc_boost\work\dh_mk_bal.py")
mk = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(mk)          # defines make()

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v3_safe.cpp", encoding="utf-8").read()


def rep(s, old, new, cnt=1):
    assert old in s, "NOTFOUND: " + old[:100]
    return s.replace(old, new, cnt)


def make2(cycb=50, kscan=False, tight=True):
    s = mk.make(cycb=cycb, kscan=False)      # balanced, original pick_k
    # 把 +2 改成"只在没余量时才升档"(几乎不改变原有档位)
    if tight:
        s = rep(s, """    // v4-balanced: 每个操作数多一个最高 digit (x_total = b_{total-1}), 乘积项数 +2
    const u32 c = (u32)((u * 64 + (size_t)k - 1) / (size_t)k + 2);
    return fft_ceil_tiers(c);""",
                """    // v4-balanced: 每个操作数多一个最高 digit, 乘积项数最多 +2; 仅在档位没有余量时才升档,
    // 以保持与 v3 完全相同的主档位选择。
    const u32 c = (u32)((u * 64 + (size_t)k - 1) / (size_t)k);
    u32 lm = fft_ceil_tiers(c);
    if (lm < c + 2) lm = fft_ceil_tiers(c + 2);
    return lm;""")
        s = rep(s, "const u32 coeffs = (u32)(F.u * 64 / F.k) + 2;", "const u32 coeffs = (u32)(F.u * 64 / F.k) + 1;")
    if kscan:
        s = rep(s, """static inline int pick_k(size_t u) {
    static const size_t gk[11] = {19ull << 4,  18ull << 6,  17ull << 8, 16ull << 10,
                                  15ull << 12, 14ull << 14, 13ull << 16, 12ull << 18,
                                  11ull << 20, 10ull << 22, ~size_t(0)};
    int i = 0;
    while (u > gk[i]) ++i;
    return 19 - i;
}""", """static inline int pick_k(size_t u) {
    int bk = 10; u32 bl = 0xffffffffu;
    for (int k = 10; k <= 19; ++k) {
        u32 lm = fft_len_for(u, k);
        if (((size_t)lm << (2 * k - 2)) > ((size_t)1 << 48)) continue;
        if (lm < bl) { bl = lm; bk = k; }
    }
    return bk;
}""")
    return s


if __name__ == "__main__":
    c = connect()
    vars = {
        "dh_c50": make2(cycb=50),
        "dh_c51": make2(cycb=51),
        "dh_c52": make2(cycb=52),
        "dh_c50k": make2(cycb=50, kscan=True),
    }
    for name, s in vars.items():
        open(rf"D:\lc_bench\{name}.cpp", "w", encoding="utf-8").write(s)
        print(name, "build", build(c, s, name), flush=True)
    rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
    cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in') and 'adv' not in l)
    for name in vars:
        bad = check(c, name, cases)
        print(f"{name}: {len(cases)-len(bad)}/{len(cases)} AC bad={bad}", flush=True)
    c.close()
