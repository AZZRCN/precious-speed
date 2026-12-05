import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, R

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v4.cpp", encoding="utf-8").read()
s = BASE

s = s.replace('#include <cstdlib>', '#include <cstdlib>\n#include <cstdio>', 1)
INSTR = r'''
// ===== 候选 3 核算: 按调用点统计 FFT 变换工作量 (transforms, ls lm*log2(lm)) =====
enum { SI_MULFFT = 0, SI_FMMUL, SI_FMPREP, SI_CYCFIX, SI_CYCPREP, SI_CYCVAR, SI_N };
static long long g_siteTr[SI_N], g_siteWk[SI_N];
static const char* g_siteName[SI_N] = {"mul_fft(linear full)", "fm_mul(Barrett qhat)", "fm_prep",
                                      "cyc_mul_fixed", "cyc_prep", "cyc_mul_var"};
static inline void siteadd(int id, long long lm, int cnt) {
    if (lm <= 0) return;
    g_siteTr[id] += cnt;
    g_siteWk[id] += (long long)cnt * lm * (63 - __builtin_clzll((unsigned long long)lm));
}
struct SiteRep { ~SiteRep() {
    long long tot = 0;
    for (int i = 0; i < SI_N; ++i) tot += g_siteWk[i];
    fprintf(stderr, "SITES total_work=%lld\n", tot);
    for (int i = 0; i < SI_N; ++i)
        if (g_siteTr[i]) fprintf(stderr, "  %-24s trans=%6lld work=%10lld %5.1f%%\n",
                                 g_siteName[i], g_siteTr[i], g_siteWk[i], 100.0 * g_siteWk[i] / (tot ? tot : 1));
} } g_siteRep;
'''
s = s.replace("using u128 = __uint128_t;", "using u128 = __uint128_t;" + INSTR, 1)


def rep(old, new):
    global s
    assert old in s, "NOTFOUND " + old[:80]
    s = s.replace(old, new, 1)


rep("    const u32 lm = fft_len_for(u, k);",
    "    const u32 lm = fft_len_for(u, k);\n    siteadd(SI_MULFFT, (long long)lm, 3);")
rep("    split_b2(b, G, nb, F.k, F.lm);",
    "    split_b2(b, G, nb, F.k, F.lm);\n    siteadd(SI_FMPREP, (long long)F.lm, 1);")
rep("static void fm_mul(const FixedFFT& F, double* G, const u64* a, int na, u64* c) {",
    "static void fm_mul(const FixedFFT& F, double* G, const u64* a, int na, u64* c) {\n    siteadd(SI_FMMUL, (long long)F.lm, 2);")
rep("    const size_t tb = split_bal(b, G, nb, k, deep ? half : (size_t)L);",
    "    const size_t tb = split_bal(b, G, nb, k, deep ? half : (size_t)L);\n    siteadd(SI_CYCPREP, (long long)L, 1);")
rep("static void cyc_mul_fixed(const CycFFT& F, double* G, const u64* a, int na, u64* out) {",
    "static void cyc_mul_fixed(const CycFFT& F, double* G, const u64* a, int na, u64* out) {\n    siteadd(SI_CYCFIX, (long long)F.lm, 2);")
rep("    split_bal(a, FB, na, k, L);",
    "    siteadd(SI_CYCVAR, (long long)L, 3);\n    split_bal(a, FB, na, k, L);")

open(r"D:\lc_bench\dh_sites.cpp", "w", encoding="utf-8").write(s)
c = connect()
print("build:", build(c, s, "dh_sites"))
for case in ["length_ratio_integer_00", "length_ratio_integer_04", "a_max_b_random_02", "length_ratio_integer_01"]:
    rc, o, e = run(c, f"cd {R} && taskset -c 0 ./bin/dh_sites < cases_dh/{case}.in > /dev/null", timeout=900)
    print(f"== {case}")
    print("\n".join(l for l in e.splitlines() if "SITES" in l or " work=" in l))
c.close()
