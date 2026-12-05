import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
EV = "cycles,instructions,branches,branch-misses"
print("=== DIV_DEC 原件: 延迟 vs 吞吐 (5 rep min) + 峰值内存 ===")
rows = []
for cs in ["r_nearly_zero_01", "burnikel_ziegler_bound_02", "medium_01", "max_00", "small_00"]:
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e {EV} -x, "
                      f"-- ./bin/dd_base < cases_dd/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o + e).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit():
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    mem = run(c, f"cd {R} && /usr/bin/time -v ./bin/dd_base < cases_dd/{cs}.in > /dev/null 2>/tmp/tv.txt; grep 'Maximum resident' /tmp/tv.txt")[1]
    kb = 0
    for line in mem.splitlines():
        if "Maximum resident" in line:
            kb = int(line.split(":")[1].strip())
    cy = d.get("cycles", 1)
    ins = d.get("instructions", 0)
    ipc = ins / cy if cy else 0
    bm = d.get("branch-misses", 0)
    br = d.get("branches", 1)
    rows.append((cs, cy, ins, ipc, kb, bm / br * 100 if br else 0))
    print(f"  {cs:24s} cyc={cy/1e6:7.2f}M ins={ins/1e6:7.1f}M "
          f"**IPC={ipc:5.2f}** peak={kb/1024:6.1f}MB branch-miss={bm/br*100 if br else 0:5.2f}%")
print("\n--- 判读 ---")
for cs, cy, ins, ipc, kb, bmp in rows:
    verdict = "延迟受限(latency-bound)" if ipc < 2.0 else ("吞吐受限(throughput-bound)" if ipc < 3.5 else "接近最优")
    print(f"  {cs:24s} IPC={ipc:.2f} -> {verdict}")
c.close()
