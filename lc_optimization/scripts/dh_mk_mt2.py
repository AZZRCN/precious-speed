import sys, re
src = open(r"E:\lc_boost\deliver\DIV_HEX_v4.cpp", encoding="utf-8").read()
s = src

POOL = r'''
// ==================== v5-MT: 极简常驻线程池（pthread，不引入 libstdc++） ====================
// 只并行"天然独立"的部分: 一次变换的顶层被 radix-3/5 列变换切成 path 个独立块,
// 每块再切 4 个独立子树 => path*4 个任务。并行只改调度, 算术顺序不变 => 输出逐字节相同。
#include <pthread.h>
static int g_nw = 1;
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
    for (;;) { int t = __atomic_fetch_add(&g_next, 1, __ATOMIC_RELAXED); if (t >= ntask) break; fn(t, arg); }
    while (__atomic_load_n(&g_done, __ATOMIC_ACQUIRE) < g_nw - 1) __builtin_ia32_pause();
}
static void mt_init(int nw) {
    if (nw < 1) nw = 1;
    if (nw > 8) nw = 8;
    g_nw = nw;
    for (int i = 1; i < nw; ++i) { pthread_t th; pthread_create(&th, nullptr, mt_worker, nullptr); pthread_detach(th); }
}
'''
s = s.replace("namespace fft {", POOL + "\nnamespace fft {", 1)

MTFUN = r'''
// ---- v5-MT: 顶层并行入口（仅 path 3/5）。base 上有 nb 个连续块, 每块 m 个复数 ----
struct MtCtx { cpx* base; u32 m; };
static void mt_fwd_task(int t, void* p) {
    MtCtx* c = (MtCtx*)p;
    const u32 q = c->m >> 2;
    const int i = t >> 2, k = t & 3;
    difRec(c->base + (size_t)c->m * i + (size_t)k * q, q, (u32)k);
}
static void fwd_blocks(cpx* base, u32 m, int nb) {
    if (g_nw <= 1 || m < 4096 || nb <= 0) { for (int i = 0; i < nb; ++i) difRec(base + (size_t)m * i, m, 0); return; }
    const u32 q = m >> 2;
    for (int i = 0; i < nb; ++i) bf2FwdOne(base + (size_t)m * i, q, twg(1));
    MtCtx c{base, m};
    mt_parallel(nb * 4, mt_fwd_task, &c);
}
static void mt_inv_task(int t, void* p) {
    MtCtx* c = (MtCtx*)p;
    const u32 q = c->m >> 2;
    const int i = t >> 2, k = t & 3;
    ditRec(c->base + (size_t)c->m * i + (size_t)k * q, q, (u32)k);
}
static void inv_blocks(cpx* base, u32 m, int nb) {
    if (g_nw <= 1 || m < 4096 || nb <= 0) { for (int i = 0; i < nb; ++i) ditRec(base + (size_t)m * i, m, 0); return; }
    const u32 q = m >> 2;
    MtCtx c{base, m};
    mt_parallel(nb * 4, mt_inv_task, &c);
    for (int i = 0; i < nb; ++i) bf2InvOne(base + (size_t)m * i, q, twg(1));
}
'''
a2 = "static void pointwise(cpx* F, cpx* G, u32 n) {"
assert a2 in s
s = s.replace(a2, MTFUN + "\n" + a2, 1)

# --- path 3 三行显式调用 -> fwd_blocks/inv_blocks(3) ---
nrep = 0
for X in ["FB", "GB", "G"]:
    for dh in ["difRec", "ditRec"]:
        fwd = "fft::fwd_blocks" if dh == "difRec" else "fft::inv_blocks"
        pat = (r"fft::" + dh + r"\(\(fft::cpx\*\)" + X + r",\s+m, 0\);\s*\n\s*"
               r"fft::" + dh + r"\(\(fft::cpx\*\)\(" + X + r" \+ 2\*\(size_t\)m\), m, 0\);\s*\n\s*"
               r"fft::" + dh + r"\(\(fft::cpx\*\)\(" + X + r" \+ 4\*\(size_t\)m\), m, 0\);")
        s, n = re.subn(pat, fwd + "((fft::cpx*)" + X + ", m, 3);", s)
        nrep += n
        print("path3 triple", X, dh, "->", n)
# --- path 3/5 循环形式 ---
for X in ["FB", "GB", "G"]:
    for pth in [3, 5]:
        for dh, fwd in [("difRec", "fft::fwd_blocks"), ("ditRec", "fft::inv_blocks")]:
            old = f"for (int i = 0; i < {pth}; ++i) fft::{dh}((fft::cpx*)({X} + 2*(size_t)m*i), m, 0);"
            n = s.count(old)
            if n: s = s.replace(old, f"{fwd}((fft::cpx*){X}, m, {pth});"); nrep += n
print("total call sites replaced:", nrep)
assert nrep >= 14, nrep      # 6 triples + >=8 loops (每个函数各一处)

# main: mt_init（默认 1 = 与 v4 完全一致）
o = '    { const char* e = getenv("FMT"); g_fmt = e ? (atoi(e) != 0) : true; }'
assert o in s
s = s.replace(o, '    { const char* e = getenv("MT"); mt_init(e ? atoi(e) : 1); }\n' + o, 1)
open(r"D:\lc_bench\dh_mt.cpp", "w", encoding="utf-8").write(s)
print("written")
