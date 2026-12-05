import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import R

CHK = r'''
// ===== 正确性自检: interleaved 路径 vs re/im 路径(经 deint/reint) 必须逐位相同 =====
static int selfcheck(unsigned q) {
    size_t n2 = 4u * q;
    double* X0 = (double*)aligned_alloc(64, sizeof(double) * 2 * n2);
    double* X1 = (double*)aligned_alloc(64, sizeof(double) * 2 * n2);
    double* Rr = (double*)aligned_alloc(64, sizeof(double) * n2);
    double* Ii = (double*)aligned_alloc(64, sizeof(double) * n2);
    unsigned s = 12345;
    for (size_t i = 0; i < 2 * n2; ++i) { s = s * 1103515245u + 12345u; X0[i] = (double)((s >> 16) & 2047) - 1024.0; }
    memcpy(X1, X0, sizeof(double) * 2 * n2);
    cpx w0 = _mm_set_pd(0.3, 0.9), w1 = _mm_set_pd(-0.4, 0.8), w2 = _mm_set_pd(0.7, 0.5);
    int bad = 0;
    // forward
    bf2Fwd_i((cpx*)X0, q, w0, w1, w2);
    deint(X1, Rr, Ii, n2); bf2Fwd_r(Rr, Ii, q, w0, w1, w2); reint(Rr, Ii, X1, n2);
    if (memcmp(X0, X1, sizeof(double) * 2 * n2)) { ++bad; printf("  FWD MISMATCH\n"); }
    // inverse
    bf2Inv_i((cpx*)X0, q, w0, w1, w2);
    deint(X1, Rr, Ii, n2); bf2Inv_r(Rr, Ii, q, w0, w1, w2); reint(Rr, Ii, X1, n2);
    if (memcmp(X0, X1, sizeof(double) * 2 * n2)) { ++bad; printf("  INV MISMATCH\n"); }
    printf("selfcheck q=%u: %s\n", q, bad ? "FAIL" : "BITWISE IDENTICAL");
    return bad;
}
'''

s = open(r"E:\lc_boost\work\bench_bf.cpp", encoding="utf-8").read()
s = s.replace("int main(int argc, char** argv) {", CHK + "\nint main(int argc, char** argv) {", 1)
s = s.replace('    unsigned q = (argc > 1) ? (unsigned)atoi(argv[1]) : 256;',
              '    unsigned q = (argc > 1) ? (unsigned)atoi(argv[1]) : 256;\n'
              '    if (getenv("SELFCHK")) { int b = 0; for (unsigned qq : {8u, 16u, 64u, 256u, 1024u}) b += selfcheck(qq); return b; }', 1)
open(r"E:\lc_boost\work\bench_bf.cpp", "w", encoding="utf-8").write(s)

c = connect()
sftp = c.open_sftp(); sftp.put(r"E:\lc_boost\work\bench_bf.cpp", f"{R}/src/bench_bf.cpp"); sftp.close()
for v in [0, 1, 2]:
    rc, o, e = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -march=znver3 -DVER={v} -o bin/bf{v} src/bench_bf.cpp 2>&1 | grep -E 'error' | head -3; ls bin/bf{v} || echo NOBIN", timeout=600)
    if "NOBIN" in o:
        print("build fail", v, o); sys.exit(1)
print("builds ok")
print(run(c, f"cd {R} && SELFCHK=1 ./bin/bf0", timeout=300)[1])
print("=== marginal cost sweep (instructions) ===")
res = {}
for v in [0, 1, 2]:
    for q in [256, 1024, 4096]:
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e instructions -x, -- ./bin/bf{v} {q} 4000", timeout=600)
        ins = None
        for l in e.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit() and p[2] == "instructions": ins = int(p[0])
        res[(v, q)] = ins
        print(f"VER={v} q={q:5d} ins={ins/1e6:8.3f}M  (complex={4000*4*q})", flush=True)
print()
print("=== marginal ins/complex (from q=256 vs q=4096 差分, 扣掉每次调用固定开销) ===")
for v in [0, 1, 2]:
    a, b = res[(v, 256)], res[(v, 4096)]
    # work: 4000 calls * 4q complex
    dc = 4000.0 * 4 * (4096 - 256)
    print(f"VER={v}: marginal = {(b-a)/dc:.4f} ins/complex   (固定开销/次 = {(a - (4096*a-b*256/4096)/1)/1:.0f})", flush=True)
c.close()
