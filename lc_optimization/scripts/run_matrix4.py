import sys, json
sys.path.insert(0, r"E:\lc_boost\work")
import mh

c = mh.connect()
cases = mh.cases(c)
out = {"deliver_v3": {}, "deliver_v4": {}}
for case in cases:
    for b in out:
        out[b][case] = mh.measure(c, b, case, 3, ev="cycles,instructions,page-faults")
    ca = out["deliver_v3"][case]["cycles"]; cb = out["deliver_v4"][case]["cycles"]
    print(f"{case:18s} {ca/1e6:7.2f}M -> {cb/1e6:7.2f}M  {(cb-ca)/ca*100:+6.2f}%", flush=True)
t1 = sum(v["cycles"] for v in out["deliver_v3"].values()); t2 = sum(v["cycles"] for v in out["deliver_v4"].values())
print(f"TOTAL {t1/1e6:.2f}M -> {t2/1e6:.2f}M  {(t2-t1)/t1*100:+.2f}%")
json.dump(out, open(r"E:\lc_boost\work\vm_mulhex_v4f.json", "w"), indent=1)
c.close()
