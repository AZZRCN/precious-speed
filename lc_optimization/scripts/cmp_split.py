import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
src = open(r"E:\lc_boost\work\iso_test.cpp", encoding="utf-8").read()
src = src.replace('''    printf("test1 split_bal17 value''', '''    {
        size_t t3 = split_bal17(A, FB, n, 1u << 20);
        printf("DUMP %zu", t3);
        for (size_t q = 0; q < t3; ++q) printf(" %.0f", FB[q]);
        printf("\\n");
    }
    printf("test1 split_bal17 value''')
open(r"E:\lc_boost\work\iso_dump.cpp", "w", encoding="utf-8").write(src)
put(c, r"E:\lc_boost\work\iso_dump.cpp", f"{R}/src/iso_dump.cpp")
run(c, f"cd {R} && g++ -O2 -std=gnu++23 -march=znver3 -o bin/iso_dump src/iso_dump.cpp 2>/dev/null")
rc, o, e = run(c, f"cd {R} && ./bin/iso_dump 2>/dev/null | grep DUMP")
c.close()

line = o.strip().split()
if not line or line[0] != "DUMP":
    print("no dump", o[:200]); sys.exit(1)
tot = int(line[1]); got = [int(x) for x in line[2:2 + tot]]

# 复现 C++ �?xorshift 种子
M = (1 << 64) - 1
s = 88172645463325252
A = []
for i in range(40):
    s ^= (s << 13) & M
    s ^= s >> 7
    s ^= (s << 17) & M
    A.append(s)
v = 0
for i, x in enumerate(A):
    v |= x << (64 * i)
MASK = 0x1FFFF
std = [(v >> (17 * j)) & MASK for j in range(tot)]
carry = 0
exp = []
for j in range(tot):
    d = std[j] + carry
    if j == tot - 1:
        exp.append(d); carry = 0
    elif d >= 65536:
        exp.append(d - 131072); carry = 1
    else:
        exp.append(d); carry = 0
bad = [(i, got[i], exp[i]) for i in range(min(len(got), len(exp))) if got[i] != exp[i]]
print("total", tot, "len(got)", len(got), "mismatches", len(bad), bad[:6])
# 精确值校�?exact = sum(d << (17 * j) for j, d in enumerate(got))
print("exact == v ?", exact == v, "diff bits", bin(exact ^ v).count("1") if exact != v else 0)
print("last digits got:", got[-4:], "exp:", exp[-4:])
