"""反解现有 difFlat 的 twiddle 规则: 打印每层的 (bs,bc,q,base,j) 与实际 twiddle 值。"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
src = open(r"E:\lc_boost\deliver\MUL_HEX_v6.cpp", encoding="utf-8").read()
i0 = src.index("namespace fft {")
i1 = src.index("}  // namespace fft") + len("}  // namespace fft")
ns = src[i0:i1]

# 只打印索引 (公式反解靠索引), 值用 Python 复算 twg, 避免 C++ 打印语法问题
ns2 = ns.replace("""        for (; j != bc; ++j, s += st) {""",
                 """        for (; j != bc; ++j, s += st) {
            fprintf(stderr, "T bs=%u bc=%u q=%u base=%u j=%u i0=%u i1=%u\\n", bs, bc, q, base, j, base + j, base2 + 2 * j);""", 1)
ns2 = ns2.replace("""        if (base == 0) { bf2FwdOne(s, q, twg(1)); j = 1, s += st; }""",
                  """        if (base == 0) { fprintf(stderr, "T bs=%u bc=%u q=%u base=%u j=0 SPECIAL twg(1)\\n", bs, bc, q, base);
                         bf2FwdOne(s, q, twg(1)); j = 1, s += st; }""", 1)
ns2 = ns2.replace("""    if (bs == 1) {""",
                  """    if (bs == 1) { fprintf(stderr, "T tail bs=%u bc=%u base=%u\\n", bs, bc, bb * bc);""", 1)
assert "T bs=" in ns2
ns2 = ns2.replace('#include <immintrin.h>', '#include <immintrin.h>\n#include <cstdio>', 1)

# 递归下来的 bb 也打印
ns2 = ns2.replace("""static void difRec(cpx* d, u32 n, u32 bb) {""",
                  """static void difRec(cpx* d, u32 n, u32 bb) {
    if (n > (1u << FFT_LEAF_LOG)) fprintf(stderr, "R n=%u bb=%u q=%u\\n", n, bb, n >> 2);""", 1)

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
using u32 = uint32_t;
using u64 = uint64_t;
using u128 = __uint128_t;
#ifndef FFT_LEAF_LOG
#define FFT_LEAF_LOG 9
#endif
__NS__
int main(int argc, char** argv) {
    u32 n = (argc > 1) ? (u32)atoi(argv[1]) : 16u;
    static double B[1 << 16];
    for (u32 i = 0; i < n; ++i) { B[2*i] = (double)(i % 7); B[2*i+1] = (double)(i % 3); }
    fft::resize(n);
    fprintf(stderr, "=== n=%u halfLog=%u halfSize=%u ===\n", n, fft::twHalfLog, fft::twHalfSize);
    fft::difFlat((fft::cpx*)B, n, 0);
    return 0;
}
'''.replace("__NS__", ns2)
open(r"E:\lc_boost\work\twdump.cpp", "w", encoding="utf-8").write(prog)
put(c, r"E:\lc_boost\work\twdump.cpp", f"{R}/src/twdump.cpp")
rc, o, e = run(c, f"cd {R} && {CXX} -o bin/twdump src/twdump.cpp 2>&1 | grep -E 'error' | head -3; test -f bin/twdump && echo BUILD_OK", timeout=600)
print(o.strip()[-100:])
for n in [16, 64]:
    rc, o, e = run(c, f"cd {R} && ./bin/twdump {n} 2>&1 >/dev/null | head -26")
    print(o)
c.close()
