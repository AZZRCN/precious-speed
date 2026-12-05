import sys, re
p = r"E:\lc_boost\deliver\DIV_HEX_v4.cpp"
s = open(p, encoding="utf-8").read()
orig = s

# ---------- 1) 加 pthread 池（放在 namespace fft 之后、全局作用域）----------
POOL = r'''
// ==================== v5-MT: 极简常驻线程池（pthread，不引入 libstdc++） ====================
// 只并行"天然独立"的部分: 一次变换的顶层被 radix-3/5/2 列变换切成 path 个独立块,
// 每块再切 4 个独立子树 => path*4 个任务。并行只改调度, 算术顺序完全不变 => 输出逐字节相同。
#include <pthread.h>
static int g_nw = 1;                       // 总 worker 数(含 main)
static void (*g_fn)(int, void*) = nullptr;
static void* g_arg = nullptr;
static int g_ntask = 0;
static volatile int g_gen = 0, g_next = 0, g_done = 0, g_quit = 0;

static void* mt_worker(void*) {
    int seen = 0;
    for (;;) {
        while (g_gen == seen) { if (g_quit) return nullptr; __builtin_ia32_pause(); }
        seen = g_gen;
        for (;;) {
            int t = __atomic_fetch_add(&g_next, 1, __ATOMIC_RELAXED);
            if (t >= g_ntask) break;
            g_fn(t, g_arg);
        }
        __atomic_fetch_add(&g_done, 1, __ATOMIC_RELEASE);
    }
}
static inline void mt_parallel(int ntask, void (*fn)(int, void*), void* arg) {
    if (g_nw <= 1 || ntask <= 1) { for (int t = 0; t < ntask; ++t) fn(t, arg); return; }
    g_fn = fn; g_arg = arg; g_ntask = ntask;
    __atomic_store_n(&g_next, 0, __ATOMIC_RELAXED);
    __atomic_store_n(&g_done, 0, __ATOMIC_RELAXED);
    __atomic_fetch_add(&g_gen, 1, __ATOMIC_RELEASE);
    for (;;) {
        int t = __atomic_fetch_add(&g_next, 1, __ATOMIC_RELAXED);
        if (t >= ntask) break;
        fn(t, arg);
    }
    while (__atomic_load_n(&g_done, __ATOMIC_ACQUIRE) < g_nw - 1) __builtin_ia32_pause();
}
static void mt_init(int nw) {
    if (nw < 1) nw = 1;
    if (nw > 8) nw = 8;
    g_nw = nw;
    for (int i = 1; i < nw; ++i) { pthread_t th; pthread_create(&th, nullptr, mt_worker, nullptr); pthread_detach(th); }
}
'''
anchor = "namespace fft {"
assert anchor in s
s = s.replace(anchor, POOL + "\nnamespace fft {", 1)

# ---------- 2) 在 ditRec 之后加并行入口 ----------
MTFUN = r'''
// ---- v5-MT: 顶层并行入口。base 上有 nb 个连续块, 每块 2*m doubles (= m 个复数) ----
struct MtFwdCtx { cpx* base; u32 m; };
static void mt_fwd_task(int t, void* p) {
    MtFwdCtx* c = (MtFwdCtx*)p;
    const u32 q = c->m >> 2;
    const int i = t >> 2, k = t & 3;
    difRec(c->base + (size_t)2 * c->m * i + (size_t)k * q, q, (u32)k);
}
static void fwd_blocks(cpx* base, u32 m, int nb) {
    if (g_nw <= 1 || m < 4096 || nb <= 0) {
        for (int i = 0; i < nb; ++i) difRec(base + (size_t)2 * m * i, m, 0);
        return;
    }
    const u32 q = m >> 2;
    for (int i = 0; i < nb; ++i) bf2FwdOne(base + (size_t)2 * m * i, q, twg(1));
    MtFwdCtx c{base, m};
    mt_parallel(nb * 4, mt_fwd_task, &c);
}
static void mt_inv_task(int t, void* p) {
    MtFwdCtx* c = (MtFwdCtx*)p;
    const u32 q = c->m >> 2;
    const int i = t >> 2, k = t & 3;
    ditRec(c->base + (size_t)2 * c->m * i + (size_t)k * q, q, (u32)k);
}
static void inv_blocks(cpx* base, u32 m, int nb) {
    if (g_nw <= 1 || m < 4096 || nb <= 0) {
        for (int i = 0; i < nb; ++i) ditRec(base + (size_t)2 * m * i, m, 0);
        return;
    }
    const u32 q = m >> 2;
    MtFwdCtx c{base, m};
    mt_parallel(nb * 4, mt_inv_task, &c);
    for (int i = 0; i < nb; ++i) bf2InvOne(base + (size_t)2 * m * i, q, twg(1));
}
// zero-hi 单块版: 顶层 difZeroHiTop 不变, 之后 4 子树并行
struct MtZhCtx { cpx* d; u32 q; };
static void mt_zh_task(int t, void* p) {
    MtZhCtx* c = (MtZhCtx*)p;
    difRec(c->d + (size_t)t * c->q, c->q, (u32)t);
}
static void fwd_zero_hi(cpx* d, u32 n) {
    if (g_nw <= 1 || n < 4096) { difRecZeroHi(d, n); return; }
    difZeroHiTop(d, n);
    MtZhCtx c{d, n >> 2};
    mt_parallel(4, mt_zh_task, &c);
}
'''
anchor2 = "static void pointwise(cpx* F, cpx* G, u32 n) {"
assert anchor2 in s
s = s.replace(anchor2, MTFUN + "\n" + anchor2, 1)

# ---------- 3) 调用点改造 ----------
def rep(old, new, expect):
    global s
    n = s.count(old)
    assert n == expect, f"count={n} expect={expect} for {old[:60]!r}"
    s = s.replace(old, new)

# zero-hi 先做（避免被后面 ts 的通用替换吃掉）
rep("if (hiA) fft::difRecZeroHi((fft::cpx*)FB, ts); else fft::difRec((fft::cpx*)FB, ts, 0);",
    "if (hiA) fft::fwd_zero_hi((fft::cpx*)FB, ts); else fft::fwd_blocks((fft::cpx*)FB, ts, 1);", 1)
rep("if (hiB) fft::difRecZeroHi((fft::cpx*)GB, ts); else fft::difRec((fft::cpx*)GB, ts, 0);",
    "if (hiB) fft::fwd_zero_hi((fft::cpx*)GB, ts); else fft::fwd_blocks((fft::cpx*)GB, ts, 1);", 1)
rep("if (hiA) fft::difRecZeroHi((fft::cpx*)FB, F.ts); else fft::difRec((fft::cpx*)FB, F.ts, 0);",
    "if (hiA) fft::fwd_zero_hi((fft::cpx*)FB, F.ts); else fft::fwd_blocks((fft::cpx*)FB, F.ts, 1);", 1)
rep("if (hiB) fft::difRecZeroHi((fft::cpx*)G, F.ts); else fft::difRec((fft::cpx*)G, F.ts, 0);",
    "if (hiB) fft::fwd_zero_hi((fft::cpx*)G, F.ts); else fft::fwd_blocks((fft::cpx*)G, F.ts, 1);", 1)

# path 3: 三次显式 difRec / ditRec（缩进无关, 用正则）
for X in ["FB", "GB", "G"]:
    for dh in ["difRec", "ditRec"]:
        fwd = "fft::fwd_blocks" if dh == "difRec" else "fft::inv_blocks"
        pat = (r"fft::" + dh + r"\(\(fft::cpx\*\)" + X + r",\s+m, 0\);\s*\n\s*"
               r"fft::" + dh + r"\(\(fft::cpx\*\)\(" + X + r" \+ 2\*\(size_t\)m\), m, 0\);\s*\n\s*"
               r"fft::" + dh + r"\(\(fft::cpx\*\)\(" + X + r" \+ 4\*\(size_t\)m\), m, 0\);")
        s, nsub = re.subn(pat, fwd + "((fft::cpx*)" + X + ", m, 3);", s)
        print("triple", X, dh, "->", nsub)
# path 3: 循环形式
for X in ["FB", "GB", "G"]:
    s = s.replace(f"for (int i = 0; i < 3; ++i) fft::difRec((fft::cpx*)({X} + 2*(size_t)m*i), m, 0);",
                  f"fft::fwd_blocks((fft::cpx*){X}, m, 3);")
    s = s.replace(f"for (int i = 0; i < 3; ++i) fft::ditRec((fft::cpx*)({X} + 2*(size_t)m*i), m, 0);",
                  f"fft::inv_blocks((fft::cpx*){X}, m, 3);")
# path 5
for X in ["FB", "GB", "G"]:
    s = s.replace(f"for (int i = 0; i < 5; ++i) fft::difRec((fft::cpx*)({X} + 2*(size_t)m*i), m, 0);",
                  f"fft::fwd_blocks((fft::cpx*){X}, m, 5);")
    s = s.replace(f"for (int i = 0; i < 5; ++i) fft::ditRec((fft::cpx*)({X} + 2*(size_t)m*i), m, 0);",
                  f"fft::inv_blocks((fft::cpx*){X}, m, 5);")
# path 2 单块
for X, T in [("FB", "ts"), ("GB", "ts"), ("FB", "F.ts"), ("G", "F.ts")]:
    s = s.replace(f"fft::difRec((fft::cpx*){X}, {T}, 0);", f"fft::fwd_blocks((fft::cpx*){X}, {T}, 1);")
    s = s.replace(f"fft::ditRec((fft::cpx*){X}, {T}, 0);", f"fft::inv_blocks((fft::cpx*){X}, {T}, 1);")

# ---------- 4) main 里初始化（MT 环境变量控制, 默认 1 = 与 v4 完全相同）----------
old_main = '    { const char* e = getenv("FMT"); g_fmt = e ? (atoi(e) != 0) : true; }'
assert old_main in s
s = s.replace(old_main, '    { const char* e = getenv("MT"); mt_init(e ? atoi(e) : 1); }\n' + old_main, 1)

open(r"D:\lc_bench\dh_mt.cpp", "w", encoding="utf-8").write(s)
print("patched; fwd_blocks sites:", s.count("fwd_blocks("), " inv_blocks sites:", s.count("inv_blocks("), " fwd_zero_hi:", s.count("fwd_zero_hi("))
