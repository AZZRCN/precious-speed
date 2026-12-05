import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
# 从 v3 重新做: thread_local -> static （而不是删除）
s = open(r"E:\lc_boost\deliver\MUL_DEC_v3.cpp", encoding="utf-8", errors="replace").read()
n_tl = s.count("thread_local")
s = s.replace("thread_local ", "static ")
print("thread_local -> static:", n_tl, " 剩余:", s.count("thread_local"))
open(r"E:\lc_boost\work\md_v5.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_v5.cpp", f"{R}/src/md_v5.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_v5 src/md_v5.cpp 2>&1 | grep -E "error" | head -5; ls bin/md_v5 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-160:])
if "BUILD_OK" not in o:
    sys.exit(1)

print("--- 峰值内存 (MB) ---")
for cs in ["medium_00", "medium_01", "medium_02", "max_max_06", "large_00", "small_00"]:
    out = run(c, f"cd {R} && /usr/bin/time -v ./bin/md_v5 < cases_md/{cs}.in > /dev/null 2>/tmp/tv.txt; grep 'Maximum resident' /tmp/tv.txt; "
                 f"grep -c . /tmp/tv.txt > /dev/null; true")[1]
    print(f"  md_v5  {cs:12s} {out.strip()[:80]}")
names = run(c, f"cd {R}/cases_md && ls *.in | sed 's/.in$//'")[1].split()
bad = []
for nm in names:
    rc, o2, e2 = run(c, f"cd {R} && ./bin/md_v5 < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o2:
        bad.append(nm)
print(f"AC {len(names)-len(bad)}/{len(names)} bad={bad}")


def stat(b, cs):
    rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions -x, "
                        f"-- ./bin/{b} < cases_md/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o2 + e2).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit():
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    return d


for cs in ["max_max_06", "fft_killer_01", "medium_00"]:
    a = stat("md_base", cs)
    b = stat("md_v5", cs)
    ca, cb = a.get("cycles", 0), b.get("cycles", 0)
    print(f"  {cs:14s} {ca/1e6:7.2f}M -> {cb/1e6:7.2f}M ({(cb-ca)/ca*100:+6.2f}%)  "
          f"ins {a.get('instructions',0)/1e6:6.1f}M -> {b.get('instructions',0)/1e6:6.1f}M")
c.close()
