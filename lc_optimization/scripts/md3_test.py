import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
s = open(r"E:\lc_boost\work\md2.cpp", encoding="utf-8").read()
# 去掉 MADV_POPULATE_WRITE
s = s.replace("""#if defined(MADV_POPULATE_WRITE)
                madvise(aligned, span, MADV_POPULATE_WRITE);   // 一次系统调用预建页
#endif
""", "")
assert "MADV_POPULATE_WRITE);   //" not in s
open(r"E:\lc_boost\work\md3.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md3.cpp", f"{R}/src/md3.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md3 src/md3.cpp 2>&1 | grep -E "error" | head -3; ls bin/md3 2>/dev/null && echo OK', timeout=900)
print("build:", o.strip()[-30:])

bad = []
names = run(c, f"cd {R} && ls cases_md/*.in | sed 's#cases_md/##;s#.in##'")[1].split()
for nm in names:
    rc, o, e = run(c, f"cd {R} && ./bin/md3 < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o:
        bad.append(nm)
print(f"AC {len(names)-len(bad)}/{len(names)} bad={bad}")


def meas(binary, case, reps=5):
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,page-faults -x, "
                      f"-- ./bin/{binary} < cases_md/{case}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o + e).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit():
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    return d


tot_a = tot_b = 0
for case in ["large_small_00", "max_max_07", "fft_killer_00", "max_max_00"]:
    a = meas("md_base", case)
    b = meas("md3", case)
    ca, cb = a.get("cycles", 0), b.get("cycles", 0)
    tot_a += ca
    tot_b += cb
    print(f"  {case:16s} base {ca/1e6:7.2f}M/f{a.get('page-faults',0):5d}  md3 {cb/1e6:7.2f}M/f{b.get('page-faults',0):5d}  {(cb-ca)/ca*100:+6.2f}%")
print(f"  合计: {(tot_b-tot_a)/tot_a*100:+.2f}%")
c.close()
