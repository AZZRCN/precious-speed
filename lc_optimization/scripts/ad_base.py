import sys, re, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
SRC = r"E:\precious_speed\BEST_20260913\ADD.CPP"
print("src:", os.path.exists(SRC), os.path.getsize(SRC) if os.path.exists(SRC) else 0)
if not os.path.exists(SRC):
    sys.exit("no source")
s = open(SRC, encoding="utf-8", errors="replace").read()
print("lines", len(s.splitlines()))
for pat in [r"std::vector", r"std::complex", r"std::string", r"iostream", r"\bmmap\b", r"madvise",
            r"MADV_HUGEPAGE", r"allocZeroed", r"FFT_LEAF_LOG", r"\bnew\b", r"fstat", r"__m256"]:
    n = len(re.findall(pat, s))
    if n:
        print(f"  {pat:20s} {n}")
put(c, SRC, f"{R}/src/ad_base.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/ad_base src/ad_base.cpp 2>&1 | grep -E "error" | head -5; ls bin/ad_base 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-30:])
names = run(c, f"cd {R} && ls cases_ad/*.in 2>/dev/null | sed 's#cases_ad/##;s#\\.in$##'")[1].split()
print("cases:", len(names))
if not names:
    print(run(c, f"cd {R} && ls | head -20")[1][:300])
    sys.exit()
res = []
for nm in names:
    rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,page-faults -x, -- ./bin/ad_base < cases_ad/{nm}.in > /tmp/o.txt 2>/tmp/s.txt; "
                      f"cat /tmp/s.txt; cmp -s /tmp/o.txt cases_ad/{nm}.out && echo AC || echo BAD", timeout=900)
    cy = 0; pf = 0; st = "?"
    for line in (o + e).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[2] == "cycles" and p[0].isdigit(): cy = max(cy, int(p[0]))
        if len(p) >= 3 and p[2] == "page-faults" and p[0].isdigit(): pf = max(pf, int(p[0]))
        if line.strip() in ("AC", "BAD"): st = line.strip()
    res.append((cy, pf, nm, st))
res.sort(reverse=True)
print("--- TOP6 ---")
for cy, pf, nm, st in res[:6]:
    print(f"  {nm:20s} {cy/1e6:7.2f}M  faults={pf:5d}  {st}")
print("AC:", sum(1 for _, _, _, st in res if st == "AC"), "/", len(res))
binding = res[0][2]
run(c, f'cd {R} && {CXX} -g -o bin/ad_g src/ad_base.cpp 2>&1|grep error|head -2; '
       f'perf record -e instructions -F 4999 -o /tmp/ad.data -- ./bin/ad_g < cases_ad/{binding}.in > /dev/null 2>/dev/null; '
       f'perf report -i /tmp/ad.data --sort=symbol --stdio 2>/dev/null | sed -n "10,22p"', timeout=1800)
print("binding:", binding)
c.close()
