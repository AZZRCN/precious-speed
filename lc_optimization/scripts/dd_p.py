import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/dd_p")
s = open(r"E:\precious_speed\BEST_20260913\DIV.CPP", encoding="utf-8", errors="replace").read()

# 探针: 切断块间 carry (结果故意错) —— 用 0 代替上一块的 carry
edits = [
    ("qsh = _mm256_insert_epi16(qsh, int(carry_q), 0);",
     "qsh = _mm256_insert_epi16(qsh, 0, 0);   // PROBE: 切断块间 carry_q"),
    ("carry_q = uint32_t(uint16_t(_mm256_extract_epi16(q16, 15)));",
     "carry_q = 0;                           // PROBE"),
    ("sw = A + B + carry_rip;", "sw = A + B;   // PROBE: 切断 carry_rip"),
]
n = 0
for old, new in edits:
    k = s.count(old)
    if k:
        s = s.replace(old, new)
        n += k
        print(f"  patched x{k}: {old[:60]}")
print("total:", n)
if n == 0:
    sys.exit("no probe site matched")

open(r"E:\lc_boost\work\dd_p.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\dd_p.cpp", f"{R}/src/dd_p.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/dd_p src/dd_p.cpp 2>&1 | grep -E "error" | head -4; ls bin/dd_p 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-120:])
if "BUILD_OK" not in o:
    sys.exit(1)


def stat(b, cs):
    rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions -x, "
                        f"-- ./bin/{b} < cases_dd/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o2 + e2).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit() and p[2] in ("cycles", "instructions"):
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    return d


print("\n=== 阶段 A 探针 (结果故意错, 只看 IPC) ===")
for cs in ["r_nearly_zero_01", "medium_01"]:
    a = stat("dd_base", cs)
    b = stat("dd_p", cs)
    ca, cb = a.get("cycles", 1), b.get("cycles", 1)
    ia, ib = a.get("instructions", 1), b.get("instructions", 1)
    print(f"  {cs:16s} base: cyc={ca/1e6:7.2f}M IPC={ia/ca:.2f} | "
          f"probe: cyc={cb/1e6:7.2f}M IPC={ib/cb:.2f}  Δcyc={(cb-ca)/ca*100:+6.2f}%")
c.close()
