import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run

c = mh.connect()
# 确认无残留
o = run(c, "pkill -9 -f 'lc/bin/' ; sleep 1; ps -eo args | grep 'lc/bin/' | grep -v grep | wc -l")[1].strip()
print("strays after kill:", o.splitlines()[-1] if o else "?")
vals = {"deliver_v6": [], "v6b": []}
for rep in range(9):
    for b in vals:
        r = mh.measure(c, b, "fft_killer_00", 1, ev="cycles")
        vals[b].append(r.get("cycles", 0))
import statistics
for b, v in vals.items():
    v2 = sorted(v)
    print(f"{b:12s} min={v2[0]:,} med={v2[4]:,} mean={int(statistics.mean(v)):,} max={v2[-1]:,}")
a = sorted(vals["deliver_v6"]); b2 = sorted(vals["v6b"])
print(f"median delta: {(b2[4]-a[4])/a[4]*100:+.2f}%   min delta: {(b2[0]-a[0])/a[0]*100:+.2f}%")
c.close()
