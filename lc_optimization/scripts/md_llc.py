import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
print("--- PMU 可用事件 (LLC/mem) ---")
rc, o, e = run(c, "cd " + R + " && perf list 2>/dev/null | grep -iE 'llc-|uncore|mem_load|memory' | head -12")
print(o.strip()[:400] or "(none)")

EV = "cycles,instructions,LLC-load-misses,LLC-store-misses,LLC-loads,cache-misses"
print("\n--- perf stat (5 rep) ---")
for case in ["large_small_00", "max_max_06", "fft_killer_01"]:
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e {EV} -x, "
                      f"-- ./bin/md_base < cases_md/{case}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o + e).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit():
            if p[2] not in d or int(p[0]) < d[p[2]]:
                d[p[2]] = int(p[0])
    if len(d) <= 2:
        print(f"  {case}: {d}  (事件可能不支持)")
        continue
    llc_l = d.get("LLC-load-misses", 0)
    llc_s = d.get("LLC-store-misses", 0)
    tot = llc_l + llc_s
    print(f"  {case:16s} cyc={d.get('cycles',0)/1e6:6.2f}M ins={d.get('instructions',0)/1e6:6.1f}M "
          f"LLC-load-miss={llc_l:,} store-miss={llc_s:,} total={tot:,}")
    print(f"      -> DRAM 流量粗估 = {tot*64/1e6:8.1f} MB (按 64B/line)  ; "
          f"cycles/miss = {d.get('cycles',0)/tot if tot else 0:.2f}")
c.close()
