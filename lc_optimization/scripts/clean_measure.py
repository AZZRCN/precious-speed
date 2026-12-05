import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run

c = mh.connect()
print(run(c, "pkill -9 -f 'lc/bin/' ; sleep 1; ps -eo args | grep -c 'lc/bin/' || true")[1].strip())
vals = {"deliver_v6": [], "v6b": []}
for rep in range(7):
    for b in vals:
        r = mh.measure(c, b, "fft_killer_00", 1, ev="cycles,instructions")
        vals[b].append((r.get("cycles", 0), r.get("instructions", 0)))
for b, v in vals.items():
    cy = sorted(x[0] for x in v)
    print(f"{b:12s} cycles min={cy[0]:,} med={cy[3]:,}  ins={min(x[1] for x in v):,}")
c.close()
