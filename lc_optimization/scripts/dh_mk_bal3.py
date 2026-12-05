import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, R, measure

import importlib.util
spec = importlib.util.spec_from_file_location("mk2", r"E:\lc_boost\work\dh_mk_bal2.py")
mk2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mk2)          # defines make2()

FOLD = '''
// 有符号 digit 序列 (L = 64*mc/k 项) -> mc 个 limb, 模 (B^mc - 1)。balanced digit 的越顶进位可为负:
// B^mc ≡ 1, 故正的加回位置 0, 负的从位置 0 减去 (若再借位则再减 1)。全 1 代表 0。
static inline void cyc_fold(const double* g, int k, int mc, u64* out) {
    i128 tmp = 0; int w = 0; size_t jj = 0;
    for (int limb = 0; limb < mc; ++limb) {
        while (w < 64) { tmp += (i128)dhrnd(g[jj++]) << w; w += k; }
        out[limb] = (u64)tmp; tmp >>= 64; w -= 64;
    }
    if (!tmp) return;
    if (tmp > 0) {
        u64 c = (u64)tmp;
        for (int i = 0; i < mc; ++i) { u128 s = (u128)out[i] + c; out[i] = (u64)s; c = (u64)(s >> 64); if (!c) break; }
        if (c) { u128 s = (u128)out[0] + c; out[0] = (u64)s; }
    } else {
        u64 b = (u64)(-tmp);
        for (int i = 0; i < mc; ++i) { u64 cur = out[i]; out[i] = cur - b; b = (cur < b) ? 1u : 0u; if (!b) break; }
        if (b) { u64 bb = 1; for (int i = 0; i < mc; ++i) { u64 cur = out[i]; out[i] = cur - bb; bb = (cur < bb) ? 1u : 0u; if (!bb) break; } }
        bool all1 = true;
        for (int i = 0; i < mc; ++i) if (out[i] != ~0ULL) { all1 = false; break; }
        if (all1) for (int i = 0; i < mc; ++i) out[i] = 0;
    }
}
'''

OLD_FIXED = '''    i128 tmp = 0; int w = 0; size_t jj = 0;
    for (int limb = 0; limb < F.mc; ++limb) {
        while (w < 64) { tmp += (i128)dhrnd(FB[jj]) << w; w += F.k; ++jj; }
        out[limb] = (u64)tmp; tmp >>= 64; w -= 64;
    }
    if (tmp) {                                   // B^mc ≡ 1 回绕
        u128 c = (u128)tmp;
        for (int i = 0; i < F.mc; ++i) { u128 s = (u128)out[i] + c; out[i] = (u64)s; c = s >> 64; if (!c) break; }
        if (c) { u128 s = (u128)out[0] + c; out[0] = (u64)s; }
    }'''

OLD_VAR = '''    i128 tmp = 0; int w = 0; size_t jj = 0;                 // digit -> limb, 进位留在环内
    for (int limb = 0; limb < mc; ++limb) {
        while (w < 64) { tmp += (i128)dhrnd(FB[jj]) << w; w += k; ++jj; }
        out[limb] = (u64)tmp; tmp >>= 64; w -= 64;
    }
    if (tmp) {                                              // B^mc ≡ 1 回绕
        u128 c = (u128)tmp;
        for (int i = 0; i < mc; ++i) { u128 s = (u128)out[i] + c; out[i] = (u64)s; c = s >> 64; if (!c) break; }
        if (c) { u128 s = (u128)out[0] + c; out[0] = (u64)s; }
    }'''


def make3(cycb=51):
    s = mk2.make2(cycb=cycb)
    END = "        if (c) { u128 s = (u128)out[0] + c; out[0] = (u64)s; }\n    }"

    def cut(s, start, repl):
        i = s.index(start)
        j = s.index(END, i) + len(END)
        return s[:i] + repl + s[j:]

    s = cut(s, "    i128 tmp = 0; int w = 0; size_t jj = 0;", "    cyc_fold(FB, F.k, F.mc, out);")
    s = cut(s, "    u128 tmp = 0; int w = 0; size_t jj = 0;", "    cyc_fold(FB, k, mc, out);")
    anchor = "__attribute__((noinline)) static void merge_b2("
    i = s.index(anchor)
    j = s.index("    tmp >>= 64, w -= 64;", i)
    j = s.index("\n}\n", j) + 3
    s = s[:j] + FOLD + s[j:]
    return s


if __name__ == "__main__":
    c = connect()
    vars = {"dh_d50": make3(50), "dh_d51": make3(51), "dh_d52": make3(52)}
    for name, s in vars.items():
        open(rf"D:\lc_bench\{name}.cpp", "w", encoding="utf-8").write(s)
        print(name, "build", build(c, s, name), flush=True)
    rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
    cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in') and 'adv' not in l)
    for name in vars:
        bad = check(c, name, cases)
        print(f"{name}: {len(cases)-len(bad)}/{len(cases)} AC bad={bad}", flush=True)
    c.close()
