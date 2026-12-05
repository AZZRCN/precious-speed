import sys, re, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")

SRC = r"E:\precious_speed\BEST_20260913\DIV.CPP"
print("src exists", os.path.exists(SRC), os.path.getsize(SRC))
s = open(SRC, encoding="utf-8", errors="replace").read()
print("lines", len(s.splitlines()))
for pat in [r"std::vector", r"std::complex", r"std::polar", r"std::string", r"iostream", r"\bmmap\b", r"madvise",
            r"MADV_HUGEPAGE", r"allocZeroed", r"FFT_LEAF_LOG", r"\bnew\b", r"calloc", r"fstat", r"INV_NEWTON_BASE_THRESHOLD"]:
    n = len(re.findall(pat, s))
    if n:
        print(f"  {pat:28s} {n}")

put(c, SRC, f"{R}/src/dd_base.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/dd_base src/dd_base.cpp 2>&1 | grep -E "error" | head -5; ls bin/dd_base 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-40:])
names = run(c, f"cd {R} && ls cases_dd/*.in 2>/dev/null | sed 's#cases_dd/##;s#.in##'")[1].split()
print("cases:", len(names), names[:6])

# 27 点各 1 rep 找最重的
res = []
for nm in names:
    rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/dd_base < cases_dd/{nm}.in > /tmp/o.txt 2>/tmp/s.txt; "
                      f"cat /tmp/s.txt; cmp -s /tmp/o.txt cases_dd/{nm}.out && echo AC || echo BAD", timeout=900)
    cy = 0; st = "?"
    for line in (o + e).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[2] == "cycles" and p[0].isdigit():
            cy = max(cy, int(p[0]))
        if line.strip() in ("AC", "BAD"):
            st = line.strip()
    res.append((cy, nm, st))
res.sort(reverse=True)
print("--- 最重的 8 个 ---")
for cy, nm, st in res[:8]:
    print(f"  {nm:32s} {cy/1e6:7.1f}M  {st}")
print("AC:", sum(1 for _, _, st in res if st == "AC"), "/", len(res))
c.close()
