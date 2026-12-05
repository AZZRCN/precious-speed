import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect(); R = "/home/azzr/lc"
BINS = ["orig_addhex", "addhex_v13", "aus_addhex_avx"]
CASE = "cases/small_00.in"
res = {}
for b in BINS:
    cy = ins = None
    for i in range(3):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < {CASE} > /dev/null", timeout=900)
        m1 = re.search(r"(\d+),,cycles", e); m2 = re.search(r"(\d+),,instructions", e)
        if m1: cy = min(cy or 10**18, int(m1.group(1)))
        if m2: ins = min(ins or 10**18, int(m2.group(1)))
    cmd = ('cd {R} && for i in $(seq 12); do s=$(date +%s%N); ./bin/{b} < {CASE} > /dev/null; '
           'e=$(date +%s%N); echo $(( (e-s)/1000 )); done | sort -n | head -1').format(R=R, b=b, CASE=CASE)
    rc, o, e = run(c, cmd, timeout=1200)
    wt = float(o.strip().splitlines()[-1]) / 1000.0
    res[b] = (cy, ins, wt)
    print(f"{b:16s} cycles={cy:12,d} ins={ins:12,d} wall_min={wt:8.2f} ms", flush=True)

print("\n以 addhex_v13 归一：")
base = res["addhex_v13"]
for b in BINS:
    cy, ins, wt = res[b]
    print(f"  {b:16s} cycles={cy/base[0]:6.3f}  wall={wt/base[2]:6.3f}  ins={ins/base[1]:6.3f}")
c.close()
