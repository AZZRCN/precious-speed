"""候选1 决策实验: 混合 radix-8 (仅 q 大的层) 的 FFT 本体 cycles。
   r4 = 现 radix-4 递归; h1/h2/h3 = 顶部 1/2/3 层用 radix-8 再交回 radix-4。
   另测 split_b2 / merge_b2 / difRecZeroHi 的独立成本 (候选3 的依据)。"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
src = open(r"E:\lc_boost\work\v7.cpp", encoding="utf-8").read()   # 含 radix-8 零件
i0 = src.index("namespace fft {")
i1 = src.index("}  // namespace fft") + len("}  // namespace fft")
ns = src[i0:i1]
j0 = src.index("// ============================ bit split / merge")
j1 = src.index("// ============================ output")
ns = ns + "\n" + src[j0:j1]

prog = r'''
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cstdio>
#include <cmath>
#include <complex>
#include <vector>
#include <math.h>
#include <immintrin.h>
using u32 = uint32_t; using u64 = uint64_t; using u128 = __uint128_t;
#ifndef FFT_LEAF_LOG
#define FFT_LEAF_LOG 9
#endif
static constexpr u32 LMMAX = 1u << 21;
static double FB[LMMAX], GB[LMMAX];
alignas(64) static u64 AB[2 * 262144];

__NS__

// 混合: 顶部 k 层 radix-8, 之后交回 radix-4 difRec
static void difHybrid(fft::cpx* d, u32 n, u32 bb, int k) {
    if (k <= 0 || n <= 4096) { fft::difRec(d, n, bb); return; }
    const u32 q = n >> 3, b8 = bb << 3;
    if (bb == 0) fft::bf3Fwd(d, q, fft::ONE8, fft::ONE8, fft::ONE8);
    else fft::bf3Fwd(d, q, fft::twg(bb), fft::twg(bb << 1), fft::twg(bb << 2));
    for (u32 i = 0; i < 8; ++i) difHybrid(d + (size_t)i * q, q, b8 | i, k - 1);
}

int main(int argc, char** argv) {
    const char* mode = (argc > 1) ? argv[1] : "r4";
    const u32 n = (argc > 2) ? (u32)strtoul(argv[2], nullptr, 0) : 524288u;   // ts
    // 填数: 与真实 digit 同量级 (0..16383), 长度 lm = 2*ts
    u64 sd = 12345;
    for (u32 i = 0; i < 2 * n; ++i) { sd = sd * 1103515245u + 12345u; FB[i] = (double)((sd >> 10) & 16383); }
    for (u32 i = 0; i < 2 * n; ++i) GB[i] = FB[i];
    fft::resize(n);
    if (!strcmp(mode, "r4")) fft::difRec((fft::cpx*)FB, n, 0);
    else if (!strcmp(mode, "h1")) difHybrid((fft::cpx*)FB, n, 0, 1);
    else if (!strcmp(mode, "h2")) difHybrid((fft::cpx*)FB, n, 0, 2);
    else if (!strcmp(mode, "h3")) difHybrid((fft::cpx*)FB, n, 0, 3);
    else if (!strcmp(mode, "h6")) difHybrid((fft::cpx*)FB, n, 0, 6);
    else if (!strcmp(mode, "inv")) fft::ditRec((fft::cpx*)FB, n, 0);
    else if (!strcmp(mode, "r8fwd")) fft::difRec8((fft::cpx*)FB, n, 0);
    else if (!strcmp(mode, "r8inv")) fft::ditRec8((fft::cpx*)FB, n, 0);
    else if (!strcmp(mode, "split")) { for (int i = 0; i < 2; ++i) split_b2(AB, GB, 100000, 14, 1u << 20); }
    else if (!strcmp(mode, "merge")) { merge_b2(AB, FB, 200000, 14); }
    else { fprintf(stderr, "bad mode\n"); return 2; }
    double s = 0;
    for (u32 i = 0; i < 2 * n; ++i) s += FB[i];
    printf("%.6e\n", s);
    return 0;
}
'''.replace("__NS__", ns)
open(r"E:\lc_boost\work\hbench.cpp", "w", encoding="utf-8").write(prog)
put(c, r"E:\lc_boost\work\hbench.cpp", f"{R}/src/hbench.cpp")
rc, o, e = run(c, f"cd {R} && rm -f bin/hbench && {CXX} -o bin/hbench src/hbench.cpp 2>&1 | grep error | head -4; ls bin/hbench 2>/dev/null || echo NOBIN", timeout=600)
print("BUILD:", o.strip()[:250])

print("--- fwd 变换 (ts=524288), 3 rep min ---")
res = {}
for mode in ["r4", "h1", "h2", "h3", "h6", "r8fwd"]:
    best = 1 << 62
    for i in range(3):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/hbench {mode} 524288 > /dev/null 2>/tmp/h.txt; cat /tmp/h.txt", timeout=600, quiet=True)
        cy = None
        for line in (o + e).splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[2] == "cycles" and p[0].isdigit(): cy = min(cy or 1 << 62, int(p[0]))
        if cy is not None: best = min(best, cy)
    res[mode] = best
    print(f"  {mode:6s} {best:>11,d}")
b = res["r4"]
for mode in ["h1", "h2", "h3", "h6", "r8fwd"]:
    print(f"  {mode:6s} vs r4: {(res[mode]-b)/b*100:+6.2f}%")
print("--- 逆变换 ---")
for mode in ["inv", "r8inv"]:
    best = 1 << 62
    for i in range(3):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/hbench {mode} 524288 > /dev/null 2>/tmp/h.txt; cat /tmp/h.txt", timeout=600, quiet=True)
        for line in (o + e).splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[2] == "cycles" and p[0].isdigit(): best = min(best, int(p[0]))
    print(f"  {mode:6s} {best:>11,d}")
print("--- split / merge 独立成本 ---")
for mode in ["split", "merge"]:
    best = 1 << 62
    for i in range(3):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/hbench {mode} 524288 > /dev/null 2>/tmp/h.txt; cat /tmp/h.txt", timeout=600, quiet=True)
        for line in (o + e).splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[2] == "cycles" and p[0].isdigit(): best = min(best, int(p[0]))
    print(f"  {mode:6s} {best:>11,d}")
c.close()
