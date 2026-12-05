import sys, json
sys.path.insert(0, r"E:\lc_boost\work")
import mh

c = mh.connect()
cases = mh.cases(c)
out = {"v2base": {}, "v6": {}}
for case in cases:
    for b in out:
        out[b][case] = mh.measure(c, b, case, 3, ev="cycles,instructions,page-faults")
    ca = out["v2base"][case]["cycles"]; cb = out["v6"][case]["cycles"]
    print(f"{case:18s} {ca/1e6:7.2f}M -> {cb/1e6:7.2f}M  {(cb-ca)/ca*100:+6.2f}%", flush=True)
t1 = sum(v["cycles"] for v in out["v2base"].values()); t2 = sum(v["cycles"] for v in out["v6"].values())
print(f"TOTAL {t1/1e6:.2f}M -> {t2/1e6:.2f}M  {(t2-t1)/t1*100:+.2f}%")
json.dump(out, open(r"E:\lc_boost\work\vm_mulhex_v6.json", "w"), indent=1)

print("--- 绑定点 5 次取最小 ---")
for case in ["fft_killer_00", "max_max_00"]:
    for b in ["v2base", "v6"]:
        r = mh.measure(c, b, case, 5, ev="cycles,instructions,branches,branch-misses,L1-dcache-load-misses,page-faults")
        print(f"{case:14s} {b:7s} " + " ".join(f"{k}={v:,}" for k, v in sorted(r.items())))
c.close()
