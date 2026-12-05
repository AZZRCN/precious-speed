"""从 deliver/MUL_HEX_v3.cpp 抽出 fft 命名空间, 生成 fftbench.cpp 微基准。

模式:
  fill N   : 只填充 n 个复数 (随机), 输出校验和  -> 基线
  fwd  N   : fill + resize + difRec(n,0)         -> fwd - fill = 单次 n 点复 FFT 代价
  inv  N   : fill + resize + ditRec(n,0)
  pw   N   : fill + resize + pointwise(F,G,n)    -> 现有 "打包谱点乘" 代价
"""
src = open(r"E:\lc_boost\deliver\MUL_HEX_v3.cpp", encoding="utf-8").read()
a = src.index("namespace fft {")
b = src.index("}  // namespace fft") + len("}  // namespace fft")
ns = src[a:b]

bench = r'''
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cmath>
#include <cstdio>
#include <complex>
#include <vector>
#include <immintrin.h>
using u32 = uint32_t;
using u64 = uint64_t;
using u128 = __uint128_t;
#ifndef FFT_LEAF_LOG
#define FFT_LEAF_LOG 9
#endif

static constexpr u32 LMMAX = 1u << 21;   // 2M doubles = 16 MiB
static double FB[LMMAX], GB[LMMAX];

__NS__

int main(int argc, char** argv) {
    if (argc < 3) { fprintf(stderr, "usage: %s mode n\n", argv[0]); return 2; }
    const char* mode = argv[1];
    u32 n = (u32)strtoul(argv[2], nullptr, 0);
    u64 s = 12345;
    for (u32 i = 0; i < 2 * n; ++i) {
        s = s * 6364136223846793005ULL + 1442695040888963407ULL;
        FB[i] = (double)(s & 16383u);
        GB[i] = (double)((s >> 20) & 16383u);
    }
    if (!strcmp(mode, "fill")) { /* nothing */ }
    else if (!strcmp(mode, "fwd")) { fft::resize(n); fft::difRec((fft::cpx*)FB, n, 0); }
    else if (!strcmp(mode, "inv")) { fft::resize(n); fft::ditRec((fft::cpx*)FB, n, 0); }
    else if (!strcmp(mode, "pw"))  { fft::resize(n); fft::pointwise((fft::cpx*)FB, (fft::cpx*)GB, n); }
    else if (!strcmp(mode, "pwsq")) { fft::resize(n); fft::pointwiseSq((fft::cpx*)FB, n); }
    else if (!strcmp(mode, "pblk")) { fft::resize(n); fft::pointwise_blk((fft::cpx*)FB, (fft::cpx*)GB, n, 1.0 / n); }
    else if (!strcmp(mode, "pcross")) {
        u32 m = n; int R = 7;
        fft::resize(m);
        fft::cpx rho = fft::mkc(std::cos(-0.3), std::sin(-0.3));
        for (int j = 1; j * 2 < R; ++j)
            fft::pointwise_cross((fft::cpx*)FB + (size_t)j * m, (fft::cpx*)FB + (size_t)(R - j) * m,
                                 (fft::cpx*)GB + (size_t)j * m, (fft::cpx*)GB + (size_t)(R - j) * m, m, rho, 1.0 / (R * (double)m));
    }
    else { fprintf(stderr, "bad mode\n"); return 2; }
    double sum = 0;
    for (u32 i = 0; i < 2 * n; ++i) sum += FB[i];
    printf("sum=%.6e\n", sum);
    return 0;
}
'''.replace("__NS__", ns)

open(r"E:\lc_boost\work\fftbench.cpp", "w", encoding="utf-8").write(bench)
print("wrote fftbench.cpp", len(bench))
