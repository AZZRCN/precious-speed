import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
names = run(c, f"cd {R}/cases_md && ls *.in | sed s/.in$//")[1].split()
bad = []
mx = 0
for nm in names:
    rc, o2, e2 = run(c, f"cd {R} && /usr/bin/time -v ./bin/md_v13 < cases_md/{nm}.in > /tmp/o.txt 2>/tmp/tv.txt; grep 'Maximum resident' /tmp/tv.txt; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o2:
        bad.append(nm)
    for line in o2.splitlines():
        if "Maximum resident" in line:
            mx = max(mx, int(line.split(":")[1].strip()))
print(f"AC {len(names)-len(bad)}/{len(names)} bad={bad}  峰值内存 max={mx/1024:.1f} MB")


def stat(b, cs, reps=10):
    vals = []
    for _ in range(reps):
        rc, o2, e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < cases_md/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt", timeout=600)
        cy = ins = 0
        for line in (o2 + e2).splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit():
                if p[2] == "cycles":
                    cy = int(p[0])
                if p[2] == "instructions":
                    ins = int(p[0])
        if cy:
            vals.append((cy, ins))
    vals.sort()
    return vals[0][0], vals[len(vals) // 2][0], vals[0][1]


for cs in ["max_max_06", "fft_killer_01"]:
    a = stat("md_v6", cs)
    b = stat("md_v13", cs)
    print(f"  {cs:14s} v6 min={a[0]/1e6:6.2f}M med={a[1]/1e6:6.2f}M | v13 min={b[0]/1e6:6.2f}M med={b[1]/1e6:6.2f}M "
          f"| Δmin={(b[0]-a[0])/a[0]*100:+.2f}%  ins {a[2]:,} -> {b[2]:,}")
print("libs:", run(c, f"cd {R} && ldd bin/md_v13 | awk '{{print $1}}' | tr '\\n' ' '")[1].strip()[:150])
c.close()
