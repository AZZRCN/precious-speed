import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh_connect = connect()

RI = r'''
// ---- re/im kernel (待验证) ----
static inline void cmul4(__m256d ar, __m256d ai, __m256d wr, __m256d wi, __m256d& rr, __m256d& ri2) {
    rr = _mm256_fmsub_pd(ar, wr, _mm256_mul_pd(ai, wi));
    ri2 = _mm256_fmadd_pd(ar, wi, _mm256_mul_pd(ai, wr));
}
static void bf2FwdRi(double* sr, double* si, u32 q,
                     double w0r, double w0i, double w1r, double w1i, double w2r, double w2i) {
    const __m256d W0R = _mm256_set1_pd(w0r), W0I = _mm256_set1_pd(w0i);
    const __m256d W1R = _mm256_set1_pd(w1r), W1I = _mm256_set1_pd(w1i);
    const __m256d W2R = _mm256_set1_pd(w2r), W2I = _mm256_set1_pd(w2i);
    for (u32 j = 0; j + 4 <= q; j += 4) {
        __m256d x0r = _mm256_loadu_pd(sr + j), x0i = _mm256_loadu_pd(si + j);
        __m256d x1r = _mm256_loadu_pd(sr + q + j), x1i = _mm256_loadu_pd(si + q + j);
        __m256d t2r, t2i, t3r, t3i;
        cmul4(_mm256_loadu_pd(sr + 2 * q + j), _mm256_loadu_pd(si + 2 * q + j), W0R, W0I, t2r, t2i);
        cmul4(_mm256_loadu_pd(sr + 3 * q + j), _mm256_loadu_pd(si + 3 * q + j), W0R, W0I, t3r, t3i);
        __m256d a0r = _mm256_add_pd(x0r, t2r), a0i = _mm256_add_pd(x0i, t2i);
        __m256d a2r = _mm256_sub_pd(x0r, t2r), a2i = _mm256_sub_pd(x0i, t2i);
        __m256d a1r = _mm256_add_pd(x1r, t3r), a1i = _mm256_add_pd(x1i, t3i);
        __m256d a3r = _mm256_sub_pd(x1r, t3r), a3i = _mm256_sub_pd(x1i, t3i);
        __m256d u1r, u1i, u3r, u3i;
        cmul4(a1r, a1i, W1R, W1I, u1r, u1i);
        cmul4(a3r, a3i, W2R, W2I, u3r, u3i);
        _mm256_storeu_pd(sr + j, _mm256_add_pd(a0r, u1r));
        _mm256_storeu_pd(si + j, _mm256_add_pd(a0i, u1i));
        _mm256_storeu_pd(sr + q + j, _mm256_sub_pd(a0r, u1r));
        _mm256_storeu_pd(si + q + j, _mm256_sub_pd(a0i, u1i));
        _mm256_storeu_pd(sr + 2 * q + j, _mm256_add_pd(a2r, u3r));
        _mm256_storeu_pd(si + 2 * q + j, _mm256_add_pd(a2i, u3i));
        _mm256_storeu_pd(sr + 3 * q + j, _mm256_sub_pd(a2r, u3r));
        _mm256_storeu_pd(si + 3 * q + j, _mm256_sub_pd(a2i, u3i));
    }
}
'''

TAIL = r'''
    // ---- re/im kernel 用同一标量参考 ----
    std::vector<double> Ar(4*(size_t)q), Ai(4*(size_t)q);
    for (u32 i = 0; i < 4*q; ++i) { Ar[i] = Src[2*i]; Ai[i] = Src[2*i+1]; }
    bf2FwdRi(Ar.data(), Ai.data(), q, wr[0], wi[0], wr[1], wi[1], wr[2], wi[2]);
    double worst2 = 0; int bad2 = 0;
    for (u32 i = 0; i < 4*q; ++i) {
        const double e = std::max(std::fabs(Ar[i] - o[i].real()), std::fabs(Ai[i] - o[i].imag()));
        if (e > 1e-9) ++bad2;
        worst2 = std::max(worst2, e);
    }
    printf("bf2FwdRi (re/im) vs 同一标量参考: worst=%.3e bad=%d/%u  %s\n",
           worst2, bad2, 4*q, bad2 == 0 ? "OK" : "**FAIL**");
    return bad != 0 || bad2 != 0;
}
'''

src = open(r"E:\lc_boost\work\kcheck.cpp", encoding="utf-8").read()
src = src.replace("int main() {", RI + "\nint main() {", 1)
src = src.replace("    return bad != 0;\n}\n", TAIL, 1)
assert "bf2FwdRi" in src and "worst2" in src
open(r"E:\lc_boost\work\kcheck2.cpp", "w", encoding="utf-8").write(src)
put(c, r"E:\lc_boost\work\kcheck2.cpp", f"{R}/src/kcheck2.cpp")
rc, o, e = run(c, f'cd {R} && g++ -O2 -std=gnu++23 -march=znver3 -o bin/kcheck2 src/kcheck2.cpp 2>&1 | grep -E "error" | head -5; ls bin/kcheck2 2>/dev/null && ./bin/kcheck2')
print(o.strip()[:700])
c.close()
