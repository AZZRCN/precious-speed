import sys, json
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run

c = mh.connect()
cases = mh.cases(c)
out = {"v2base": {}, "v4": {}}
for case in cases:
    for b in out:
        out[b][case] = mh.measure(c, b, case, 3, ev="cycles,instructions,page-faults")
    ca = out["v2base"][case]["cycles"]; cb = out["v4"][case]["cycles"]
    print(f"{case:18s} {ca/1e6:7.2f}M -> {cb/1e6:7.2f}M  {(cb-ca)/ca*100:+6.2f}%", flush=True)
t1 = sum(v["cycles"] for v in out["v2base"].values()); t2 = sum(v["cycles"] for v in out["v4"].values())
print(f"TOTAL {t1/1e6:.2f}M -> {t2/1e6:.2f}M  {(t2-t1)/t1*100:+.2f}%")
sel = ["fft_killer_00", "max_max_00"]
for b in out:
    print(b, "sum(sel)", sum(out[b][s]["cycles"] for s in sel) / 1e6)
json.dump(out, open(r"E:\lc_boost\work\vm_mulhex_v4.json", "w"), indent=1)

# pipe 输入 (非 regular file) 回退路径验证
for case in ["fft_killer_00", "frame", "small_00", "example_00"]:
    if case == "frame":
        continue
    rc, o, e = run(c, f"cd /home/azzr/lc && cat cases_mh/{case}.in | ./bin/v4 > /tmp/pp.txt; "
                      f"cmp -s /tmp/pp.txt cases_mh/{case}.out && echo PIPE_OK || echo PIPE_BAD", timeout=600)
    print(case, o.strip())
c.close()
