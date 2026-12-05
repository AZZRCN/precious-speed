import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


raw = sh(f"cd {R} && ls cases_ad/*.in").split()
cases = [x.split("/")[-1][:-3] for x in raw]
bins = ["v4final", "v5"]
best = {b: {} for b in bins}
for case in cases:
    for b in bins:
        m = {}
        for i in range(2):
            o = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/{b} < cases_ad/{case}.in > /dev/null")
            for l in o.splitlines():
                p = l.split(",")
                if len(p) >= 3 and p[0].isdigit():
                    m[p[2]] = min(m.get(p[2], 1 << 62), int(p[0]))
        best[b][case] = m
print("%-20s %18s %18s" % ("case", "v4", "v5"))
tv = {b: 0 for b in bins}
for case in cases:
    row = "%-20s" % case
    for b in bins:
        m = best[b][case]
        tv[b] += m.get("cycles", 0)
        row += " %8.2fM/%4d" % (m.get("cycles", 0) / 1e6, m.get("page-faults", 0))
    print(row)
print("%-20s %8.2fM      %8.2fM" % ("TOTAL", tv["v4final"] / 1e6, tv["v5"] / 1e6))
c.close()
