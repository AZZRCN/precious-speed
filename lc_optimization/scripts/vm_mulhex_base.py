import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
sftp.put(r"D:\lc_bench\mh_cases.tgz", f"{R}/mh_cases.tgz")
sftp.put(r"E:\precious_speed\BEST_20260913\MUL HEX.CPP", f"{R}/src/mulhex_orig.cpp")
sftp.close()
print(run(c, f"cd {R} && rm -rf cases_mh && mkdir -p cases_mh && tar xzf mh_cases.tgz -C cases_mh && ls cases_mh/*.in | wc -l")[1])
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/mulhex_orig src/mulhex_orig.cpp 2>&1 | head -5; echo RC=$?")[1])

EV = "cycles,instructions"
rows = []
rc, out, err = run(c, f"cd {R} && ls cases_mh/*.in", timeout=120)
cases = [l.split("/")[-1][:-3] for l in out.split() if l.endswith(".in")]
for case in cases:
    best = {}
    for i in range(3):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e {EV} -x, -- ./bin/mulhex_orig < cases_mh/{case}.in > /dev/null", timeout=600)
        for line in e.splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    rows.append((case, best.get("cycles", 0), best.get("instructions", 0)))
rows.sort(key=lambda r: -r[1])
print(f"{'case':22s} {'cycles':>14s} {'ins':>14s}  {'us@3.3GHz':>9s}")
for n, cy, ins in rows:
    print(f"{n:22s} {cy:14,d} {ins:14,d}  {cy/3300:9.1f}")
c.close()
