import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import R

c = connect()
rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in') and 'adv' not in l)
bins = ["DIV_HEX_v2", "final_v3", "final_v3safe", "aus_divhex_z"]
tot = {b: 0 for b in bins}
rows = []
for case in cases:
    row = {}
    for b in bins:
        best = None
        for i in range(2):
            rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases_dh/{case}.in > /dev/null", timeout=900)
            m = re.search(r"(\d+),,cycles", e)
            if m:
                v = int(m.group(1)); best = v if best is None else min(best, v)
        row[b] = best or 0
        tot[b] += row[b]
    rows.append((case, row))
    print(f"{case:28s} v2={row['DIV_HEX_v2']/1e6:8.2f} v3={row['final_v3']/1e6:8.2f} v3safe={row['final_v3safe']/1e6:8.2f} aus={row['aus_divhex_z']/1e6:8.2f}", flush=True)
print()
for b in bins:
    print(f"{b:14s} total={tot[b]/1e6:9.2f}M")
print(f"v3/v2 = {tot['final_v3']/tot['DIV_HEX_v2']:.4f}   v3/aus = {tot['final_v3']/tot['aus_divhex_z']:.4f}   v3safe/v2 = {tot['final_v3safe']/tot['DIV_HEX_v2']:.4f}")
c.close()
