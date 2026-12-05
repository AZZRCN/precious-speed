import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import R

c = connect()
print("load:", run(c, 'cat /proc/loadavg', timeout=60)[1].strip())
rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in') and 'adv' not in l)
bins = ["final_v3", "dh_h51", "dh_h52", "dh_h50"]
reps = 3
res = {b: {} for b in bins}
for case in cases:
    for b in bins:
        bc, bi = 1 << 62, 1 << 62
        for i in range(reps):
            rc2, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < cases_dh/{case}.in > /dev/null", timeout=900)
            m = re.search(r"(\d+),,cycles", e); n = re.search(r"(\d+),,instructions", e)
            if m: bc = min(bc, int(m.group(1)))
            if n: bi = min(bi, int(n.group(1)))
        res[b][case] = (bc, bi)
    print(f"{case:28s} " + " ".join(f"{b}:{res[b][case][0]/1e6:7.2f}M/{res[b][case][1]/1e6:6.1f}Mi" for b in bins), flush=True)
print()
for b in bins:
    mx = max(res[b][x][0] for x in cases); mxi = max(res[b][x][1] for x in cases)
    sm = sum(res[b][x][0] for x in cases)
    worst = max(cases, key=lambda x: res[b][x][0])
    print(f"{b:10s} MAXcyc={mx/1e6:7.2f}M ({worst})  MAXins={mxi/1e6:6.1f}Mi  SUMcyc={sm/1e6:8.1f}M")
c.close()
