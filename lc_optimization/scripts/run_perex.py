import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run

c = mh.connect()
cases = mh.cases(c)
print("--- 每个 case 的示例数 (行数-1) ---")
for case in cases:
    rc, o, e = run(c, f"cd /home/azzr/lc && wc -l < cases_mh/{case}.in")
    print(f"{case:18s} lines={o.strip()}")
print("--- branch 统计 (v2base vs v4) ---")
for case in ["fft_killer_00", "small_00", "medium_00"]:
    for b in ["v2base", "v4"]:
        r = mh.measure(c, b, case, 3, ev="instructions,branches,branch-misses")
        print(f"{case:14s} {b:7s} ins={r.get('instructions',0):>12,d} br={r.get('branches',0):>11,d} "
              f"misp={r.get('branch-misses',0):>7,d} ({r.get('branch-misses',0)/max(1,r.get('branches',1))*100:.3f}%)")
c.close()
