import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

OURS = open(r"E:\lc_boost\deliver\DIV_HEX_v2.cpp", encoding="utf-8").read()
AUS = open(r"E:\lc_boost\_lc\src\414628_division_of_hex_big_integers_0.028s.cpp", encoding="utf-8").read()

# ---------- ours ----------
o = OURS
o = o.replace('#pragma GCC target("avx2,fma,bmi,bmi2,popcnt,lzcnt")',
'''#pragma GCC target("avx2,fma,bmi,bmi2,popcnt,lzcnt")
#include <cstdio>
static long long g_fftn = 0, g_fftwork = 0;
static inline void fftadd(long long lm, int cnt) {
    g_fftn += cnt;
    int lg = 63 - __builtin_clzll((unsigned long long)lm);
    g_fftwork += (long long)cnt * lm * lg;
}
struct FftRep { ~FftRep() { fprintf(stderr, "FFTSUM trans=%lld pts=%lld work=%lld\\n", g_fftn, g_fftwork, g_fftwork); } } g_fftrep;''', 1)
assert "g_fftwork" in o

# mul_fft: 3 transforms of lm  (marker: capacity guard line)
o = o.replace("    if (lm > LMMAX) { mul_bf(a, na, b, nb, c); return; }",
              "    if (lm > LMMAX) { mul_bf(a, na, b, nb, c); return; }\n    fftadd(lm, 3);", 1)
# fm_prep: 1
o = o.replace("    split_b2(b, G, nb, F.k, F.lm);\n    if (F.path == 3) {",
              "    split_b2(b, G, nb, F.k, F.lm);\n    fftadd(F.lm, 1);\n    if (F.path == 3) {", 1)
# fm_mul: 2
o = o.replace("    split_b2(a, FB, na, F.k, F.lm);   // v18-P2b",
              "    split_b2(a, FB, na, F.k, F.lm);   // v18-P2b\n    fftadd(F.lm, 2);", 1)
open(r"D:\lc_bench\dh_fftcount.cpp", "w", encoding="utf-8").write(o)

# ---------- aus ----------
a = AUS
a = a.replace("namespace infint_detail {",
'''static long long g_fftn = 0, g_fftwork = 0;
struct AusFftRep { ~AusFftRep() { fprintf(stderr, "AUSFFT trans=%lld pts=%lld work=%lld\\n", g_fftn, g_fftwork, g_fftwork); } } g_ausfftrep;
namespace infint_detail {''', 1)
a = a.replace("    inline int fftForward(double *re, double *im, const FftPlan &p, const W *a, int n) {\n        int len = 1 << p.lg;",
              "    inline int fftForward(double *re, double *im, const FftPlan &p, const W *a, int n) {\n        int len = 1 << p.lg;\n        { long long d = 2LL * (p.r << p.lg); g_fftn++; g_fftwork += d * (63 - __builtin_clzll((unsigned long long)d)); }", 1)
a = a.replace("    inline void fftProduct(W *r, int len, const FftPlan &p, double *xr, double *xi, const double *yr, const double *yi, int pieces, bool cyclic) {\n        int n = 1 << p.lg;",
              "    inline void fftProduct(W *r, int len, const FftPlan &p, double *xr, double *xi, const double *yr, const double *yi, int pieces, bool cyclic) {\n        int n = 1 << p.lg;\n        { long long d = 2LL * (p.r << p.lg); g_fftn++; g_fftwork += d * (63 - __builtin_clzll((unsigned long long)d)); }", 1)
open(r"D:\lc_bench\aus_fftcount.cpp", "w", encoding="utf-8").write(a)

c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
for nm, pth in [("dh_fftcount", r"D:\lc_bench\dh_fftcount.cpp"), ("aus_fftcount", r"D:\lc_bench\aus_fftcount.cpp")]:
    sftp.put(pth, f"{R}/src/{nm}.cpp")
sftp.close()
for nm in ["dh_fftcount", "aus_fftcount"]:
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/{nm} src/{nm}.cpp 2>/dev/null; ls bin/{nm} 2>/dev/null || echo NOBIN", timeout=1200)
    ok = "NOBIN" not in out
    print(nm, "BUILD", "OK" if ok else "FAIL", flush=True)
    if ok:
        for case in ["length_ratio_integer_00", "a_max_b_random_02", "length_ratio_integer_01"]:
            rc, o2, e2 = run(c, f"cd {R} && taskset -c 0 ./bin/{nm} < cases_dh/{case}.in > /dev/null", timeout=900)
            print("  ", case, [l for l in e2.splitlines() if "FFT" in l], flush=True)
c.close()
