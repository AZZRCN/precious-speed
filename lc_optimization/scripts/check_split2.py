import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -march=znver3"

src = open(r"E:\lc_boost\work\v10.cpp", encoding="utf-8").read()
a = src.index("static size_t split_bal17")
b = src.index("// k=17: 64 个 digit")
split_fn = src[a:b]

prog = r'''
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <cstdlib>
using u64 = uint64_t; using u32 = uint32_t; using u128 = __uint128_t;
static const size_t N = 701;
static u64 LIMBS[2048];
static double D[1 << 16];
__SPLIT__
int main(int argc, char**) {
    u64 s = 1234567;
    for (size_t i = 0; i < N; ++i) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; LIMBS[i] = s; }
    size_t t = split_bal17(LIMBS, D, N, 1u << 16);
    for (size_t i = 0; i < N; ++i) printf("L %016llx\n", (unsigned long long)LIMBS[i]);
    printf("T %zu\n", t);
    for (size_t i = 0; i < t; ++i) printf("D %.0f\n", D[i]);
    return 0;
}
'''.replace("__SPLIT__", split_fn)
open(r"E:\lc_boost\work\splitd.cpp", "w", encoding="utf-8").write(prog)
put(c, r"E:\lc_boost\work\splitd.cpp", f"{R}/src/splitd.cpp")
run(c, f"cd {R} && {CXX} -o bin/splitd src/splitd.cpp 2>&1 | grep error | head -3")
rc, o, e = run(c, f"cd {R} && ./bin/splitd")
c.close()

limbs, digits, n = [], [], 0
mode = None
for line in o.splitlines():
    p = line.split()
    if not p: continue
    if p[0] == "L": limbs.append(int(p[1], 16))
    elif p[0] == "T": n = int(p[1])
    elif p[0] == "D": digits.append(int(float(p[1])))
v = 0
for i, x in enumerate(limbs): v |= x << (64 * i)
rec = sum(d << (17 * j) for j, d in enumerate(digits))
print(f"n_limbs={len(limbs)} total_digits={n} len(digits)={len(digits)}")
print("exact == v ?", rec == v)
if rec != v:
    diff = rec ^ v
    print("diff bits:", bin(diff).count("1"), "lowest set bit:", (diff & -diff).bit_length() - 1)
    # 定位到 digit
    for j, d in enumerate(digits):
        if abs(d) > 65536:
            print("out-of-range digit at", j, "=", d)
            break
    print("last 3 digits:", digits[-3:], "first 3:", digits[:3])
