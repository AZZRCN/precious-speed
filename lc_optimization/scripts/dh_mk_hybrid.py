import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, R

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v3_safe.cpp", encoding="utf-8").read()   # CYCB=50, LL10, THP, noSTL

NEW_FUNCS = r'''
// ==================== v4: balanced(有符号) digit 分裂 — 仅用于环形(cyclic)乘法 ====================
// 动机: 环形卷积的精度判据是 "系数上界 = d * (digit 上界)^2 <= 2^CYCB"。
//   非平衡 digit 上界 2^k; 平衡表示 x_j = d_j + b_{j-1} - b_j*2^k (b_j = [d_j >= 2^(k-1)])
//   满足 |x_j| <= 2^(k-1), 且 sum x_j 2^(kj) 精确等于原数 (裂项相消)。
//   => 系数上界小 4 倍 (白送 2 bit), 于是同样的 CYCB 能选更大的 k / 更短的 FFT 档,
//      而绝对余量不变。实测: CYCB=50+balanced 与旧 CYCB=52+非平衡 选到同一档, 但系数上界只有 1/4。
//   (Ausp3x 的库用的就是这个手法。)
static inline int64_t dhrnd(double v) { return (int64_t)(v + (v >= 0.0 ? 0.5 : -0.5)); }

// 平衡分裂: g[0..pieces) 为有符号 digit, pieces = ceil(64n/k) + 1。
// 若 zlim 不够放最高位, 则把 x_total 折回末位 (末位退回非平衡, 数学仍精确)。
static size_t split_bal(const u64* src, double* g, size_t n, int k, size_t zlim) {
    const size_t total = ((n << 6) + (size_t)k - 1) / (size_t)k;
    const unsigned char* base = (const unsigned char*)src;
    const u32 m = (1u << k) - 1;
    size_t j = 0;
    int bprev = 0;
    size_t vend = ((n << 6) >= 32) ? ((n << 6) - 32) / (size_t)k : 0;
    if (vend > total) vend = total;
    vend &= ~(size_t)7;
    if (vend) {
        const __m256i off0 = _mm256_setr_epi32(0, k, 2 * k, 3 * k, 4 * k, 5 * k, 6 * k, 7 * k);
        const __m256i step = _mm256_set1_epi32(8 * k);
        const __m256i mv = _mm256_set1_epi32((int)m);
        const __m256i m7 = _mm256_set1_epi32(7);
        const __m256i halfm1 = _mm256_set1_epi32((int)((1u << (k - 1)) - 1));
        const __m256i one = _mm256_set1_epi32(1);
        const __m256i rot = _mm256_setr_epi32(7, 0, 1, 2, 3, 4, 5, 6);
        __m256i bit = off0;
        for (; j < vend; j += 8) {
            __m256i bo = _mm256_srli_epi32(bit, 3);
            __m256i sh = _mm256_and_si256(bit, m7);
            __m256i w = _mm256_i32gather_epi32((const int*)base, bo, 1);
            w = _mm256_and_si256(_mm256_srlv_epi32(w, sh), mv);
            __m256i bb = _mm256_and_si256(_mm256_cmpgt_epi32(w, halfm1), one);
            __m256i bs = _mm256_permutevar8x32_epi32(bb, rot);
            bs = _mm256_blend_epi32(bs, _mm256_set1_epi32(bprev), 0x01);
            __m256i x = _mm256_sub_epi32(_mm256_add_epi32(w, bs), _mm256_slli_epi32(bb, k));
            _mm256_storeu_pd(g + j, _mm256_cvtepi32_pd(_mm256_castsi256_si128(x)));
            _mm256_storeu_pd(g + j + 4, _mm256_cvtepi32_pd(_mm256_extracti128_si256(x, 1)));
            bprev = _mm256_extract_epi32(bb, 7);
            bit = _mm256_add_epi32(bit, step);
        }
    }
    for (; j < total; ++j) {
        const size_t b = j * (size_t)k;
        const size_t li = b >> 6;
        const int sh = (int)(b & 63);
        u64 v = (li < n) ? (src[li] >> sh) : 0;
        if (sh && li + 1 < n) v |= src[li + 1] << (64 - sh);
        const u32 dd = (u32)(v & m);
        const int bj = (int)(dd >> (k - 1)) & 1;
        g[j] = (double)((int)dd + bprev - (bj << k));
        bprev = bj;
    }
    size_t pieces;
    if (zlim > total) { g[total] = (double)bprev; pieces = total + 1; }
    else { if (bprev) g[total - 1] += (double)((u32)1 << k); pieces = total; }
    if (zlim > pieces) std::memset(g + pieces, 0, (zlim - pieces) * 8);
    return pieces;
}

// 有符号 digit 序列 (L = 64*mc/k 项) -> mc 个 limb, 模 (B^mc - 1)。
// balanced digit 的越顶进位可为负: B^mc ≡ 1, 故正的加回位置 0, 负的从位置 0 减去
// (若再借位则再减 1)。全 1 代表 0。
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


def rep(s, old, new, cnt=1):
    assert old in s, "NOTFOUND: " + old[:110]
    return s.replace(old, new, cnt)


def make_hybrid(cycb=51):
    s = BASE
    s = rep(s, "using u128 = __uint128_t;", "using u128 = __uint128_t;\nusing i128 = __int128;")
    # 插入新函数: 放在 merge_b2 之后 (dhrnd 需要在那之前?)
    anchor = "// FFT 实系数槽位数"
    assert anchor in s
    s = s.replace(anchor, NEW_FUNCS + "\n" + anchor, 1)
    # cyclic 三处改用 split_bal
    s = rep(s, "    const size_t tb = split_b2(b, G, nb, k, deep ? half : (size_t)L);",
               "    const size_t tb = split_bal(b, G, nb, k, deep ? half : (size_t)L);")
    s = rep(s, "    const size_t ta = split_b2(a, FB, na, F.k, deep ? half : (size_t)F.lm);",
               "    const size_t ta = split_bal(a, FB, na, F.k, deep ? half : (size_t)F.lm);")
    s = rep(s, "    split_b2(a, FB, na, k, L);                              // zlim=L: L = 64mc/k >= ceil(64na/k)\n"
               "    split_b2(b, GB, nb, k, L);",
               "    split_bal(a, FB, na, k, L);                             // v4: balanced, 精度上界小 4x\n"
               "    split_bal(b, GB, nb, k, L);")
    # 两处环形 digit->limb 改用 cyc_fold
    END = "        if (c) { u128 s = (u128)out[0] + c; out[0] = (u64)s; }\n    }"

    def cut(s, start, repl):
        i = s.index(start)
        j = s.index(END, i) + len(END)
        return s[:i] + repl + s[j:]

    s = cut(s, "    u128 tmp = 0; int w = 0; size_t jj = 0;\n    for (int limb = 0; limb < F.mc; ++limb) {",
            "    cyc_fold(FB, F.k, F.mc, out);")
    s = cut(s, "    u128 tmp = 0; int w = 0; size_t jj = 0;                 // digit -> limb",
            "    cyc_fold(FB, k, mc, out);")
    # pick_cyclic: balanced 上界
    s = rep(s, "if (d > ((size_t)1 << g_cycbudget_log2) >> (2 * k)) continue;   // d*2^(2k) <= 2^CYCB",
               "if (d > ((size_t)1 << g_cycbudget_log2) >> (2 * k - 2)) continue;   // v4-balanced: d*2^(2k-2) <= 2^CYCB")
    # CYCB default
    s = rep(s, "g_cycbudget_log2 = e ? atoi(e) : 50;", f"g_cycbudget_log2 = e ? atoi(e) : {cycb};")
    s = rep(s, "static int  g_cycbudget_log2 = 50;", f"static int  g_cycbudget_log2 = {cycb};")
    return s


if __name__ == "__main__":
    c = connect()
    vars = {"dh_h50": make_hybrid(50), "dh_h51": make_hybrid(51), "dh_h52": make_hybrid(52)}
    for name, s in vars.items():
        open(rf"D:\lc_bench\{name}.cpp", "w", encoding="utf-8").write(s)
        print(name, "build", build(c, s, name), flush=True)
    rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
    cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in') and 'adv' not in l)
    for name in vars:
        bad = check(c, name, cases)
        print(f"{name}: {len(cases)-len(bad)}/{len(cases)} AC bad={bad}", flush=True)
    c.close()
