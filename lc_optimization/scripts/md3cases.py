import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
CASES = ["large_small_00", "max_max_06", "fft_killer_01"]

def stat(binary, case, reps=5):
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions,page-faults -x, "
                      f"-- ./bin/{binary} < cases_md/{case}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o + e).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit():
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    return d

print("=== 原件 v1 (md_base) 三个 0.025 点，5 rep min ===")
base = {}
for cs in CASES:
    d = stat("md_base", cs)
    base[cs] = d
    print(f"  {cs:16s} cyc={d.get('cycles',0)/1e6:7.2f}M ins={d.get('instructions',0)/1e6:7.2f}M faults={d.get('page-faults',0)}")

print("\n=== 各自 profile (instructions) ===")
for cs in CASES:
    rc, o, e = run(c, f"cd {R} && perf record -e instructions -F 3999 -o /tmp/p_{cs}.data -- ./bin/md_g < cases_md/{cs}.in > /dev/null 2>/dev/null; "
                      f"perf report -i /tmp/p_{cs}.data --sort=symbol --stdio 2>/dev/null | sed -n '10,17p'", timeout=900)
    print(f"--- {cs} ---")
    print(o.strip()[:900])
c.close()
