import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
src = open(r"E:\lc_boost\work\ri_fwd.cpp", encoding="utf-8").read()

# 1) 插入 bf2FwdOneRi (base==0 特化: w0=w1=1, 只有 w2)
ONE = r'''
// base==0 块特化: w0 = w1 = 1, 只有 w2 (对应交付版 bf2FwdOne)
static void bf2FwdOneRi(double* sr, double* si, u32 q, double w2r, double w2i) {
    const __m256d W2R = _mm256_set1_pd(w2r), W2I = _mm256_set1_pd(w2i);
    u32 j = 0;
    for (; j + 4 <= q; j += 4) {
        __m256d x0r = _mm256_loadu_pd(sr + j), x0i = _mm256_loadu_pd(si + j);
        __m256d x1r = _mm256_loadu_pd(sr + q + j), x1i = _mm256_loadu_pd(si + q + j);
        __m256d x2r = _mm256_loadu_pd(sr + 2 * q + j), x2i = _mm256_loadu_pd(si + 2 * q + j);
        __m256d x3r = _mm256_loadu_pd(sr + 3 * q + j), x3i = _mm256_loadu_pd(si + 3 * q + j);
        __m256d a0r = _mm256_add_pd(x0r, x2r), a0i = _mm256_add_pd(x0i, x2i);
        __m256d a2r = _mm256_sub_pd(x0r, x2r), a2i = _mm256_sub_pd(x0i, x2i);
        __m256d a1r = _mm256_add_pd(x1r, x3r), a1i = _mm256_add_pd(x1i, x3i);
        __m256d a3r = _mm256_sub_pd(x1r, x3r), a3i = _mm256_sub_pd(x1i, x3i);
        __m256d u3r, u3i;
        cmul4(a3r, a3i, W2R, W2I, u3r, u3i);
        _mm256_storeu_pd(sr + j, _mm256_add_pd(a0r, a1r));
        _mm256_storeu_pd(si + j, _mm256_add_pd(a0i, a1i));
        _mm256_storeu_pd(sr + q + j, _mm256_sub_pd(a0r, a1r));
        _mm256_storeu_pd(si + q + j, _mm256_sub_pd(a0i, a1i));
        _mm256_storeu_pd(sr + 2 * q + j, _mm256_add_pd(a2r, u3r));
        _mm256_storeu_pd(si + 2 * q + j, _mm256_add_pd(a2i, u3i));
        _mm256_storeu_pd(sr + 3 * q + j, _mm256_sub_pd(a2r, u3r));
        _mm256_storeu_pd(si + 3 * q + j, _mm256_sub_pd(a2i, u3i));
    }
    for (; j < q; ++j) {
        const double x0r = sr[j], x0i = si[j], x1r = sr[q+j], x1i = si[q+j];
        const double x2r = sr[2*q+j], x2i = si[2*q+j], x3r = sr[3*q+j], x3i = si[3*q+j];
        const double a0r = x0r+x2r, a0i = x0i+x2i, a2r = x0r-x2r, a2i = x0i-x2i;
        const double a1r = x1r+x3r, a1i = x1i+x3i, a3r = x1r-x3r, a3i = x1i-x3i;
        const double u3r = a3r*w2r - a3i*w2i, u3i = a3r*w2i + a3i*w2r;
        sr[j] = a0r+a1r; si[j] = a0i+a1i;
        sr[q+j] = a0r-a1r; si[q+j] = a0i-a1i;
        sr[2*q+j] = a2r+u3r; si[2*q+j] = a2i+u3i;
        sr[3*q+j] = a2r-u3r; si[3*q+j] = a2i-u3i;
    }
}
'''
anchor = "// difRec 的 re/im 版 (结构完全镜像交付版)"
assert anchor in src
src = src.replace(anchor, ONE + anchor, 1)

# 2) 重写 difFlatRi: 两级 twlo/twhi (hi 每块一次) + One 特化
i0 = src.index("static void difFlatRi(double* dr, double* di, u32 n, u32 bb) {")
i1 = src.index("static void difRecRi(double* dr, double* di, u32 n, u32 bb) {")
NEW = r'''static void difFlatRi(double* dr, double* di, u32 n, u32 bb) {
    u32 bc = 1, bs = n >> 1, st = n;
    for (; bs >= 2; bc <<= 2, st = bs >> 1, bs >>= 2) {
        const u32 q = bs >> 1, base = bb * bc, base2 = base << 1;
        u32 j = 0; double* sr0 = dr; double* si0 = di;
        if (base == 0) {
            double w2r, w2i; twc(fft::twg(1), w2r, w2i);
            bf2FwdOneRi(sr0, si0, q, w2r, w2i);      // 特化: w0=w1=1
            j = 1; sr0 += st; si0 += st;
        }
        if ((bc << 1) <= fft::twHalfSize) {           // hi 每层只算一次 (两级查表)
            const fft::cpx hiA = fft::twhi(base), hiB = fft::twhi(base2);
            for (; j != bc; ++j, sr0 += st, si0 += st) {
                double w0r, w0i, w1r, w1i;
                twc(fft::twlo(base + j, hiA), w0r, w0i);
                twc(fft::twlo(base2 + 2 * j, hiB), w1r, w1i);
                bf2Ri(sr0, si0, q, w0r, w0i, w1r, w1i, -w1i, w1r);
            }
        } else {
            for (; j != bc; ++j, sr0 += st, si0 += st) {
                double w0r, w0i, w1r, w1i;
                twc(fft::twg(base + j), w0r, w0i);
                twc(fft::twg(base2 + 2 * j), w1r, w1i);
                bf2Ri(sr0, si0, q, w0r, w0i, w1r, w1i, -w1i, w1r);
            }
        }
    }
    if (bs == 1) {
        const u32 base = bb * bc;
        u32 j = 0; double* sr0 = dr; double* si0 = di;
        if (base == 0) {
            double* p = sr0; double* pi2 = si0;
            const double xr = p[0], xi = pi2[0], yr = p[1], yi = pi2[1];
            p[0] = xr + yr; pi2[0] = xi + yi; p[1] = xr - yr; pi2[1] = xi - yi;
            j = 1; sr0 += 2; si0 += 2;
        }
        for (; j != bc; ++j, sr0 += 2, si0 += 2) {
            double w0r, w0i; twc(fft::twg(base + j), w0r, w0i);
            const double xr = sr0[0], xi = si0[0], yr = sr0[1], yi = si0[1];
            const double tr = yr * w0r - yi * w0i, ti = yr * w0i + yi * w0r;
            sr0[0] = xr + tr; si0[0] = xi + ti; sr0[1] = xr - tr; si0[1] = xi - ti;
        }
    }
}
'''
src = src[:i0] + NEW + src[i1:]
# difRecRi 的 bb==0 分支也用特化
src = src.replace('''    if (bb == 0) {
        double w2r, w2i; twc(fft::twg(1), w2r, w2i);
        bf2Ri(dr, di, q, 1.0, 0.0, 1.0, 0.0, w2r, w2i);
    } else {''', '''    if (bb == 0) {
        double w2r, w2i; twc(fft::twg(1), w2r, w2i);
        bf2FwdOneRi(dr, di, q, w2r, w2i);
    } else {''', 1)
assert "bf2FwdOneRi" in src and "twHalfSize" in src
open(r"E:\lc_boost\work\ri_fwd2.cpp", "w", encoding="utf-8").write(src)

put(c, r"E:\lc_boost\work\ri_fwd2.cpp", f"{R}/src/ri_fwd2.cpp")
rc, o, e = run(c, f'cd {R} && g++ -O2 -std=gnu++23 -march=znver3 -o bin/ri_fwd2 src/ri_fwd2.cpp 2>&1 | grep -E "error" | head -5; ls bin/ri_fwd2 2>/dev/null && ./bin/ri_fwd2 4096')
print("CHECK:", o.strip()[:400])

def m(binary, mode, n="524288"):
    best = {}
    for _ in range(3):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e instructions,cycles -x, -- ./bin/{binary} {n} bench {mode} > /dev/null 2>/tmp/r2.txt; cat /tmp/r2.txt", timeout=900)
        for line in (o + e).splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    return best

a = m("ri_fwd", "il")
b = m("ri_fwd2", "ri")
print(f"il : ins={a['instructions']:,} cyc={a['cycles']:,}")
print(f"ri2: ins={b['instructions']:,} cyc={b['cycles']:,}")
print(f"ins 降幅 {(1-b['instructions']/a['instructions'])*100:+.2f}%   cyc 降幅 {(1-b['cycles']/a['cycles'])*100:+.2f}%")
c.close()
