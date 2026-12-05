import sys, re, json
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, R

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v4.cpp", encoding="utf-8").read()
s = BASE
s = s.replace('#include <cstdlib>', '#include <cstdlib>\n#include <cstdio>', 1)

INSTR = r'''
// ===== 诊断插桩: (a) 各调用点 FFT 工作量 (b) 除法分发统计 =====
enum { DS_MULFFT = 0, DS_FMMUL, DS_FMPREP, DS_CYCFIX, DS_CYCPREP, DS_CYCVAR, DS_N };
static long long g_siteTr[DS_N], g_siteWk[DS_N];
static const char* g_siteNm[DS_N] = {"mul_fft_variable", "fm_mul_cached", "fm_prep_build",
                                    "cyc_mul_fixed_cached", "cyc_prep_build", "cyc_mul_var_variable"};
static inline void siteadd(int id, long long lm, int cnt) {
    if (lm <= 0) return;
    g_siteTr[id] += cnt;
    g_siteWk[id] += (long long)cnt * lm * (63 - __builtin_clzll((unsigned long long)lm));
}
static long long g_nKnuth = 0, g_nNewt = 0, g_nBz = 0;
static long long g_qlimbMin = (1LL << 62), g_qlimbMax = -1, g_nbMin = (1LL << 62);
static long long g_nKnuthByQ = 0;
static long long g_qh[8];
static inline void qhist(long long q) {
    int b = q < 32 ? 0 : q < 64 ? 1 : q < 128 ? 2 : q < 256 ? 3 : q < 1024 ? 4 : q < 8192 ? 5 : q < 65536 ? 6 : 7;
    g_qh[b]++;
}
struct DiagRep { ~DiagRep() {
    long long tot = 0;
    for (int i = 0; i < DS_N; ++i) tot += g_siteWk[i];
    fprintf(stderr, "SITESTOTAL %lld\n", tot);
    for (int i = 0; i < DS_N; ++i)
        if (g_siteTr[i]) fprintf(stderr, "SITE %s %lld %lld\n", g_siteNm[i], g_siteTr[i], g_siteWk[i]);
    fprintf(stderr, "DISPO %lld %lld %lld %lld\n", g_nKnuth, g_nKnuthByQ, g_nNewt, g_nBz);
    fprintf(stderr, "DISPR %lld %lld %lld\n", g_qlimbMin, g_qlimbMax, g_nbMin);
    fprintf(stderr, "QH %lld %lld %lld %lld %lld %lld %lld %lld\n",
            g_qh[0], g_qh[1], g_qh[2], g_qh[3], g_qh[4], g_qh[5], g_qh[6], g_qh[7]);
} } g_diagRep;
'''
s = s.replace("using u128 = __uint128_t;", "using u128 = __uint128_t;" + INSTR, 1)

def rep(old, new):
    global s
    assert old in s, "NOTFOUND " + old[:80]
    s = s.replace(old, new, 1)

rep("    const u32 lm = fft_len_for(u, k);", "    const u32 lm = fft_len_for(u, k);\n    siteadd(DS_MULFFT, (long long)lm, 3);")
rep("    split_b2(b, G, nb, F.k, F.lm);", "    split_b2(b, G, nb, F.k, F.lm);\n    siteadd(DS_FMPREP, (long long)F.lm, 1);")
rep("static void fm_mul(const FixedFFT& F, double* G, const u64* a, int na, u64* c) {",
    "static void fm_mul(const FixedFFT& F, double* G, const u64* a, int na, u64* c) {\n    siteadd(DS_FMMUL, (long long)F.lm, 2);")
rep("    const size_t tb = split_bal(b, G, nb, k, deep ? half : (size_t)L);",
    "    const size_t tb = split_bal(b, G, nb, k, deep ? half : (size_t)L);\n    siteadd(DS_CYCPREP, (long long)L, 1);")
rep("static void cyc_mul_fixed(const CycFFT& F, double* G, const u64* a, int na, u64* out) {",
    "static void cyc_mul_fixed(const CycFFT& F, double* G, const u64* a, int na, u64* out) {\n    siteadd(DS_CYCFIX, (long long)F.lm, 2);")
rep("    split_bal(a, FB, na, k, L);", "    siteadd(DS_CYCVAR, (long long)L, 3);\n    split_bal(a, FB, na, k, L);")

old_disp = """        if (nb < BZ_MIN || na - nb + 1 <= KD_QMAX) {
            knuthD(A, na, B, nb, Qout, Rout);"""
assert old_disp in s
s = s.replace(old_disp, """        { long long q = (long long)na - nb + 1;
          qhist(q);
          if (q < g_qlimbMin) g_qlimbMin = q;
          if (q > g_qlimbMax) g_qlimbMax = q;
          if (nb < g_nbMin) g_nbMin = nb; }
        if (nb < BZ_MIN || na - nb + 1 <= KD_QMAX) {
            ++g_nKnuth;
            if (!(nb < BZ_MIN)) ++g_nKnuthByQ;
            knuthD(A, na, B, nb, Qout, Rout);""", 1)
old_n = "        } else if (newton_ok && !g_bzall) {"
assert old_n in s
s = s.replace(old_n, "        } else if ((++g_nNewt, newton_ok && !g_bzall)) {", 1)
old_b = """        } else {
            wp = WORK;
            bz_divide(A, na, B, nb, Qout, Rout);"""
assert old_b in s
s = s.replace(old_b, """        } else {
            ++g_nBz;
            wp = WORK;
            bz_divide(A, na, B, nb, Qout, Rout);""", 1)

open(r"D:\lc_bench\dh_diag.cpp", "w", encoding="utf-8").write(s)
c = connect()
print("build:", build(c, s, "dh_diag"))
rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in'))

PAT_SITE = re.compile(r"^SITE (\S+) (\d+) (\d+)$")
PAT_TOT = re.compile(r"^SITESTOTAL (\d+)$")
PAT_DO = re.compile(r"^DISPO (\d+) (\d+) (\d+) (\d+)$")
PAT_DR = re.compile(r"^DISPR (\d+) (\d+) (-?\d+)$")
PAT_QH = re.compile(r"^QH ((?:\d+ ){7}\d+)$")

rows = {}
for case in cases:
    rc, o, e = run(c, f"cd {R} && taskset -c 0 ./bin/dh_diag < cases_dh/{case}.in > /dev/null", timeout=900)
    d = {"sites": {}, "disp": None, "qr": None, "qh": None}
    for line in e.splitlines():
        m = PAT_TOT.match(line)
        if m: d["total"] = int(m.group(1)); continue
        m = PAT_SITE.match(line)
        if m: d["sites"][m.group(1)] = (int(m.group(2)), int(m.group(3))); continue
        m = PAT_DO.match(line)
        if m: d["disp"] = tuple(int(x) for x in m.groups()); continue
        m = PAT_DR.match(line)
        if m: d["qr"] = tuple(int(x) for x in m.groups()); continue
        m = PAT_QH.match(line)
        if m: d["qh"] = [int(x) for x in m.group(1).split()]; continue
    rows[case] = d

print()
print("%-28s %10s  %s" % ("case", "FFT work", "site share (variable-only in brackets)"))
for case in cases:
    d = rows[case]
    t = d.get("total", 0)
    if t == 0:
        print("%-28s %10s  (no FFT)" % (case, "-")); continue
    parts = " ".join(f"{k}={v[1]*100.0/t:.1f}%" for k, v in d["sites"].items())
    print("%-28s %10.2fM  %s" % (case, t / 1e6, parts))
print()
print("--- 分发选择 (knuth, knuth_byQ, newton, bz) + qlimb(min,max) + nb(min) ---")
for case in cases:
    d = rows[case]
    if d["disp"]:
        print("%-28s knuth=%-6d byQ=%-6d newton=%-4d bz=%-4d | qlimb %d..%d nb_min=%d | qh=%s"
              % (case, d["disp"][0], d["disp"][1], d["disp"][2], d["disp"][3],
                 d["qr"][0], d["qr"][1], d["qr"][2], d["qh"]))
json.dump(rows, open(r"D:\lc_bench\diag.json", "w"), indent=1)
c.close()
