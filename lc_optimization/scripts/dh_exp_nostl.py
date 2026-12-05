import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, measure, show

BASE = open(r"D:\lc_bench\dh_thp.cpp", encoding="utf-8").read()
s = BASE


def rep(old, new, cnt=1):
    global s
    assert old in s, "NOTFOUND: " + old[:90]
    s = s.replace(old, new, cnt)


# ---- 1) resize(): std::complex/std::polar -> libm sin/cos ----
rep("""        std::complex<double> f = std::polar(1.0, sp * a0), s = std::polar(1.0, sp * a1);
        twbase[i] = _mm_set_pd(f.imag(), f.real());
        twbase[i | halfSize] = _mm_set_pd(s.imag(), s.real());""",
    """        const double g0 = sp * a0, g1 = sp * a1;
        twbase[i] = _mm_set_pd(std::sin(g0), std::cos(g0));
        twbase[i | halfSize] = _mm_set_pd(std::sin(g1), std::cos(g1));""")

# ---- 2) drop the dead split-radix experiment ----
rep("    if (g_sr && bb == 0) { sr_dif(d, n, g_sr_rev); return; }\n", "")
rep("static void sr_dif(cpx* a, u32 n, int revmode);  // 前向声明 (定义见下方 SR 块, 同 namespace fft)\n", "")
i = s.index("// ===== SR-gated split-radix DIF drop-in (前向) =====")
j = s.index("static void ditRec(cpx* d, u32 n, u32 bb) {")
s = s[:i] + s[j:]
rep("static bool g_sr = false;                 // SR=1 -> 前向用 split-radix DIF drop-in (默认关, 不动稳定版)\n"
    "static int  g_sr_rev = 0;                 // 位反转模式: 0=二进制(默认), 1=base-4 (SRCMP 决定)\n", "")
rep('    { const char* e = getenv("SR"); g_sr = e ? (atoi(e) != 0) : false; }\n'
    '    { const char* e = getenv("SRREV"); if (e) g_sr_rev = atoi(e); }\n'
    '    if (g_sr) fft::sr_init_pi();   // 预计算置换缓存, 防止处理期 get_pi 改写全局 twbase\n'
    '    if (getenv("SRCMP")) { return fft::sr_cmp_main(); }\n', "")

# ---- 3) MR_Tw: std::vector<cpx> -> fixed arrays (H,NH <= 2048 for lm <= 2^23) ----
rep("""    struct MR_Tw {                       // 顶层蝶形旋转因子: O(sqrt(m)) 两级小表 (同 v13 twbase/twg)
        std::vector<cpx> lo3, hi3;  size_t cached3 = 0;  u32 hl3 = 0, hmask3 = 0;
        std::vector<cpx> lo5, hi5;  size_t cached5 = 0;  u32 hl5 = 0, hmask5 = 0;
        static void build(size_t m, double rad, std::vector<cpx>& lo, std::vector<cpx>& hi,
                          u32& hl, u32& hmask) {
            const u32 bits = (u32)(63 - __builtin_clzll((unsigned long long)m));
            const u32 h = bits >> 1, H = 1u << h, NH = (u32)(m >> h);
            lo.resize(H); hi.resize(NH);
            for (u32 i = 0; i < H; ++i) { double a = rad * (double)i; lo[i] = mkc(std::cos(a), std::sin(a)); }
            for (u32 i = 0; i < NH; ++i) { double a = rad * (double)((size_t)i << h); hi[i] = mkc(std::cos(a), std::sin(a)); }
            hl = h; hmask = H - 1;
        }
        void ensure3(size_t m) {
            if (cached3 == m && !lo3.empty()) return;
            build(m, -3.14159265358979323846 * 2.0 / (3.0 * (double)m), lo3, hi3, hl3, hmask3);
            cached3 = m;
        }
        void ensure5(size_t m) {
            if (cached5 == m && !lo5.empty()) return;
            build(m, -3.14159265358979323846 * 2.0 / (5.0 * (double)m), lo5, hi5, hl5, hmask5);
            cached5 = m;
        }
    };""",
    """    // v3-NOSTL: 定长静态表替掉 std::vector (去掉 libstdc++ 启动开销 + 全局构造函数)。
    //   上限: m = ts/path, ts = lm/2 <= LMMAX/2 = 2^22 => bits<=22 => H=2^(bits/2)<=2^11, NH=m>>h<=2^11.
    struct MR_Tw {                       // 顶层蝶形旋转因子: O(sqrt(m)) 两级小表 (同 v13 twbase/twg)
        static constexpr u32 CAPT = 2048;
        alignas(64) cpx lo3[CAPT], hi3[CAPT];  size_t cached3 = 0;  u32 hl3 = 0, hmask3 = 0;
        alignas(64) cpx lo5[CAPT], hi5[CAPT];  size_t cached5 = 0;  u32 hl5 = 0, hmask5 = 0;
        static void build(size_t m, double rad, cpx* lo, cpx* hi, u32& hl, u32& hmask) {
            const u32 bits = (u32)(63 - __builtin_clzll((unsigned long long)m));
            const u32 h = bits >> 1, H = 1u << h, NH = (u32)(m >> h);
            if (H > CAPT || NH > CAPT) return;          // 不会发生 (lm <= 2^23)
            for (u32 i = 0; i < H; ++i) { double a = rad * (double)i; lo[i] = mkc(std::cos(a), std::sin(a)); }
            for (u32 i = 0; i < NH; ++i) { double a = rad * (double)((size_t)i << h); hi[i] = mkc(std::cos(a), std::sin(a)); }
            hl = h; hmask = H - 1;
        }
        void ensure3(size_t m) {
            if (cached3 == m) return;
            build(m, -3.14159265358979323846 * 2.0 / (3.0 * (double)m), lo3, hi3, hl3, hmask3);
            cached3 = m;
        }
        void ensure5(size_t m) {
            if (cached5 == m) return;
            build(m, -3.14159265358979323846 * 2.0 / (5.0 * (double)m), lo5, hi5, hl5, hmask5);
            cached5 = m;
        }
    };""")
s = s.replace("g_mr_tw.lo3.data()", "g_mr_tw.lo3").replace("g_mr_tw.hi3.data()", "g_mr_tw.hi3")
s = s.replace("g_mr_tw.lo5.data()", "g_mr_tw.lo5").replace("g_mr_tw.hi5.data()", "g_mr_tw.hi5")

# ---- 4) MR_Q: std::vector<u32> -> malloc'd buffers (libc, keeps libstdc++ out) ----
rep("""    struct MR_Q {
        std::vector<u32> q;
        std::vector<u32> rv;
        u32 cached = 0;
        const u32* get(u32 m) {
            if (cached == m && !q.empty()) return q.data();
            const u32 bits = (u32)(31 - __builtin_clz(m));
            rv.resize(m); q.resize(m);
            rv[0] = 0;
            for (u32 p = 1; p < m; ++p) rv[p] = (rv[p >> 1] >> 1) | ((p & 1u) << (bits - 1));
            for (u32 p = 0; p < m; ++p) q[p] = rv[(1u + m - rv[p]) & (m - 1)];
            cached = m;
            return q.data();
        }
    };""",
    """    struct MR_Q {
        u32* q = nullptr; u32* rv = nullptr; u32 cap = 0, cached = 0;   // v3-NOSTL: 不用 std::vector
        const u32* get(u32 m) {
            if (cached == m) return q;
            if (m > cap) {
                free(q); free(rv);
                q = (u32*)malloc((size_t)m * 4); rv = (u32*)malloc((size_t)m * 4); cap = m;
            }
            const u32 bits = (u32)(31 - __builtin_clz(m));
            rv[0] = 0;
            for (u32 p = 1; p < m; ++p) rv[p] = (rv[p >> 1] >> 1) | ((p & 1u) << (bits - 1));
            for (u32 p = 0; p < m; ++p) q[p] = rv[(1u + m - rv[p]) & (m - 1)];
            cached = m;
            return q;
        }
    };""")

# ---- 5) drop now-unused STL headers ----
rep("#include <complex>\n#include <vector>\n", "")

open(r"D:\lc_bench\dh_nostl.cpp", "w", encoding="utf-8").write(s)
print("residual std::vector/complex/polar:",
      sum(s.count(w) for w in ["std::vector", "std::complex", "std::polar"]),
      " g_sr:", s.count("g_sr"), " size:", len(s))

c = connect()
if build(c, s, "dh_nostl"):
    bad = check(c, "dh_nostl", ["length_ratio_integer_00", "a_max_b_random_02", "max_00", "medium_02", "small_00", "example_00"])
    print("BAD:", bad)
    ref = measure(c, "dh_thp")
    show("dh_thp", ref)
    show("dh_nostl", measure(c, "dh_nostl"), ref=ref)
    print(run(c, "cd /home/azzr/lc && ldd bin/dh_nostl", timeout=60)[1])
c.close()
