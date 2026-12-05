"""反解现有 difFlat 的 twiddle 规则: 打印每层每块的 (bs,bc,q,base,j,w0,w1,w2), 并与 W_n^k 对照。"""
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

# 在 difFlat 里加打印
ns2 = ns.replace("""            for (; j != bc; ++j, s += st) {
                const cpx w1 = twlo(base2 + 2 * j, hiB);
                bf2Fwd(s, q, twlo(base + j, hiA), w1, mulI(w1));
            }""",
"""            for (; j != bc; ++j, s += st) {
                const cpx w1 = twlo(base2 + 2 * j, hiB);
                fprintf(stderr, "L bs=%u bc=%u q=%u base=%u j=%u w0=(%.6f,%.6f) w1=(%.6f,%.6f) w2=(%.6f,%.6f)\\n",
                        bs, bc, q, base, j, _mm_cvtsd_f64(twlo(base + j, hiA)), _mm_cvtsd_f64(_mm_unpackhi_pd(twlo(base + j, hiA)),
                        _mm_cvtsd_f64(w1), _mm_cvtsd_f64(_mm_unpackhi_pd(w1), _mm_cvtsd_f64(mulI(w1)), _mm_cvtsd_f64(_mm_unpackhi_pd(mulI(w1), mulI(w1)));
                bf2Fwd(s, q, twlo(base + j, hiA), w1, mulI(w1));
            }""", 1)
ns2 = ns2.replace("""        if (base == 0) { bf2FwdOne(s, q, twg(1)); j = 1, s += st; }""",
"""        if (base == 0) { fprintf(stderr, "L bs=%u bc=%u q=%u base=%u j=0 ONEspecial w2=(%.6f,%.6f)\\n",
                                        bs, bc, q, base, _mm_cvtsd_f64(twg(1)), _mm_cvtsd_f64(_mm_unpackhi_pd(twg(1), twg(1)));
                         bf2FwdOne(s, q, twg(1)); j = 1, s += st; }""", 1)
assert "ONEspecial" in ns2
ns2 = ns2.replace('#include <immintrin.h>', '#include <immintrin.h>\n#include <cstdio>', 1)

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
    fprintf(stderr, "=== n=%u, halfLog=%u halfSize=%u ===\n", n, fft::twHalfLog, fft::twHalfSize);
    fft::difFlat((fft::cpx*)B, n, 0);
    return 0;
}
'''.replace("__NS__", ns2)
open(r"E:\lc_boost\work\twdump.cpp", "w", encoding="utf-8").write(prog)
put(c, r"E:\lc_boost\work\twdump.cpp", f"{R}/src/twdump.cpp")
rc, o, e = run(c, f"cd {R} && {CXX} -o bin/twdump src/twdump.cpp 2>&1 | grep -E 'error' | head -3; test -f bin/twdump && echo BUILD_OK", timeout=600)
print(o.strip()[-120:])
for n in [16, 64]:
    rc, o, e = run(c, f"cd {R} && ./bin/twdump {n} 2>&1 >/dev/null | head -22")
    print(o)
c.close()
