import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/md_v8")
s = open(r"E:\lc_boost\work\md_v7.cpp", encoding="utf-8").read()   # v5+v6 合并版
SHIM = r'''
// ---- 去 libstdc++: 用 POD 复数替代 std::complex<double>（算术完全一致）----
#include <math.h>
struct Cpxd {
    double re, im;
    Cpxd() : re(0), im(0) {}
    Cpxd(double r) : re(r), im(0) {}
    Cpxd(double r, double i) : re(r), im(i) {}
    double real() const { return re; }
    double imag() const { return im; }
};
static inline Cpxd operator+(Cpxd a, Cpxd b) { return Cpxd(a.re + b.re, a.im + b.im); }
static inline Cpxd operator-(Cpxd a, Cpxd b) { return Cpxd(a.re - b.re, a.im - b.im); }
static inline Cpxd operator*(Cpxd a, Cpxd b) { return Cpxd(a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re); }
static inline Cpxd operator/(Cpxd a, double s) { return Cpxd(a.re / s, a.im / s); }
static inline Cpxd& operator*=(Cpxd& a, Cpxd b) { a = Cpxd(a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re); return a; }
static inline Cpxd& operator+=(Cpxd& a, Cpxd b) { a.re += b.re; a.im += b.im; return a; }
static inline Cpxd conj(Cpxd a) { return Cpxd(a.re, -a.im); }
static inline Cpxd polar(double r, double t) { return Cpxd(r * ::cos(t), r * ::sin(t)); }
'''
s = SHIM + s
n1 = s.count("std::complex<double>")
s = s.replace("std::complex<double>", "Cpxd")
n2 = s.count("std::polar")
s = s.replace("std::polar", "polar")
n3 = s.count("std::conj")
s = s.replace("std::conj", "conj")
print(f"std::complex->Cpxd: {n1}, std::polar->polar: {n2}, std::conj->conj: {n3}")
open(r"E:\lc_boost\work\md_v8.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_v8.cpp", f"{R}/src/md_v8.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_v8 src/md_v8.cpp 2>&1 | grep -E "error" | head -6; ls bin/md_v8 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-400:])
if "BUILD_OK" in o:
    print("syms:", run(c, f"cd {R} && nm -u bin/md_v8 | grep -cE 'GLIBCXX|CXXABI'; ldd bin/md_v8 | wc -l")[1].strip()[:60])
c.close()
