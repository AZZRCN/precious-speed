import sys, json
sys.path.insert(0, r"E:\lc_boost\work")
import mh

c = mh.connect()
cases = mh.cases(c)
bins = ["v2base", "v3f"]
out = {b: {} for b in bins}
for case in cases:
    for b in bins:
        r = mh.measure(c, b, case, 3, ev="cycles,instructions,page-faults")
        out[b][case] = r
    a, bb = out["v2base"][case], out["v3f"][case]
    ca, cb = a.get("cycles", 0), bb.get("cycles", 0)
    print(f"{case:18s} base={ca/1e6:7.2f}M  v3f={cb/1e6:7.2f}M  {(cb-ca)/ca*100:+6.2f}%  ins {a.get('instructions',0)/1e6:7.1f}M -> {bb.get('instructions',0)/1e6:7.1f}M  pf {a.get('page-faults',0)}->{bb.get('page-faults',0)}", flush=True)
tot = sum(out["v2base"][x].get("cycles", 0) for x in cases)
tot2 = sum(out["v3f"][x].get("cycles", 0) for x in cases)
print(f"TOTAL base={tot/1e6:.2f}M  v3f={tot2/1e6:.2f}M  {(tot2-tot)/tot*100:+.2f}%")
json.dump(out, open(r"E:\lc_boost\work\vm_mulhex_v3f.json", "w"), indent=1)
c.close()
