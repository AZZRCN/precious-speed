import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/dd_x")
s = open(r"E:\precious_speed\BEST_20260913\DIV.CPP", encoding="utf-8", errors="replace").read()
n = 0
for old, new in [
    ("if (high1 >= divisor_high)", "if (__builtin_expect(high1 >= divisor_high, 0))"),
    ("if (len2 >= 2)", "if (__builtin_expect(len2 >= 2, 1))"),
    ("if (bf)", "if (__builtin_expect(bf, 0))"),
]:
    k = s.count(old)
    s = s.replace(old, new)
    n += k
    print(f"  {old[:40]:42s} x{k}")
print("patched:", n)
open(r"E:\lc_boost\work\dd_x.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\dd_x.cpp", f"{R}/src/dd_x.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/dd_x src/dd_x.cpp 2>&1 | grep -E "error" | head -4; ls bin/dd_x 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-120:])
if "BUILD_OK" not in o:
    sys.exit(1)
names = run(c, f"cd {R}/cases_dd && ls *.in | sed s/.in$//")[1].split()
bad = []
for nm in names:
    rc, o2, e2 = run(c, f"cd {R} && ./bin/dd_x < cases_dd/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_dd/{nm}.out && echo AC || echo BAD")
    if "BAD" in o2:
        bad.append(nm)
print(f"AC {len(names)-len(bad)}/{len(names)} bad={bad}")


def stat(b, cs):
    rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions,branch-misses -x, "
                        f"-- ./bin/{b} < cases_dd/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o2 + e2).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit() and p[2] in ("cycles", "instructions", "branch-misses"):
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    return d


for cs in ["r_nearly_zero_01", "medium_01"]:
    a = stat("dd_base", cs)
    b = stat("dd_x", cs)
    ca, cb = a.get("cycles", 0), b.get("cycles", 0)
    print(f"  {cs:16s} cyc {ca/1e6:7.2f}M -> {cb/1e6:7.2f}M ({(cb-ca)/ca*100:+6.2f}%)  "
          f"IPC {a.get('instructions',0)/ca:.2f} -> {b.get('instructions',0)/cb:.2f}  "
          f"bmiss {a.get('branch-misses',0):,} -> {b.get('branch-misses',0):,}")
c.close()
