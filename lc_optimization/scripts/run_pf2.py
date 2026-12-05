import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh

c = mh.connect()
bins = ["v3c", "v3d32_4", "v3d32_2", "v3d64_4"]
cases = ["fft_killer_00", "max_max_00", "large_00", "large_small_00", "medium_00",
         "power_00", "small_00", "zero_00"]
res = {}
for b in bins:
    res[b] = {}
    for case in cases:
        res[b][case] = mh.measure(c, b, case, 3).get("cycles", 0)
hdr = f"{'case':16s}" + "".join(f"{b:>12s}" for b in bins)
print(hdr)
for case in cases:
    row = f"{case:16s}"
    base = res[bins[0]][case]
    for b in bins:
        v = res[b][case]
        row += f"{v/1e6:>8.2f}M{'':2s}" if b == bins[0] else f"{v/1e6:>8.2f}M{(v-base)/base*100:>+5.1f}%"
    print(row)
print()
for b in bins:
    tot = sum(res[b].values())
    print(f"{b:10s} sum={tot/1e6:.2f}M")
c.close()
