import sys, json
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run

R = "/home/azzr/lc"
c = mh.connect()

src = open(r"E:\lc_boost\work\v5.cpp", encoding="utf-8").read()
old = "// HEX multiplication v4  (2026-12-04, 在 v3 基础上再 -4.9%; 全部 23 点逐字节 AC)"
assert old in src
new = """// HEX multiplication v5  (2026-12-04, 在 v4 基础上: pointwise_blk 向量化)
//  10) pointwise_blk (混合 radix 路径的块内点乘) 原来是 pointwise 的**标量**副本,
//      现在与纯 2 幂 pointwise 共用同一份 AVX2 实现; 已用隔离测试证明与标量版逐位相同。
//      受益者: large_00/01/02 (radix-5) 实测 -1.1~-1.2%, large_small_00 -0.6%。
//      绑定点 fft_killer/max_max 走纯 2 幂路径, 不受影响 (符合预期)。
//
// HEX multiplication v4  (2026-12-04, 在 v3 基础上再 -4.9%; 全部 23 点逐字节 AC)"""
src = src.replace(old, new, 1)
open(r"E:\lc_boost\deliver\MUL_HEX_v5.cpp", "w", encoding="utf-8").write(src)
print("wrote deliver/MUL_HEX_v5.cpp")

mh.build(c, r"E:\lc_boost\deliver\MUL_HEX_v5.cpp", "deliver_v5")
mh.check(c, "deliver_v5")
for case in ["fft_killer_00", "large_00", "small_00"]:
    rc, o, e = run(c, f"cd {R} && cat cases_mh/{case}.in | ./bin/deliver_v5 > /tmp/q.txt 2>/dev/null; "
                      f"cmp -s /tmp/q.txt cases_mh/{case}.out && echo PIPE_OK || echo PIPE_BAD")
    print(case, o.strip())

print("--- 全量 23 点: v4 -> v5 (3 rep min) ---")
cases = mh.cases(c)
out = {"deliver_v4": {}, "deliver_v5": {}}
for case in cases:
    for b in out:
        out[b][case] = mh.measure(c, b, case, 3, ev="cycles")
    ca = out["deliver_v4"][case]["cycles"]; cb = out["deliver_v5"][case]["cycles"]
    print(f"{case:18s} {ca/1e6:7.2f}M -> {cb/1e6:7.2f}M  {(cb-ca)/ca*100:+6.2f}%", flush=True)
t1 = sum(v["cycles"] for v in out["deliver_v4"].values()); t2 = sum(v["cycles"] for v in out["deliver_v5"].values())
print(f"TOTAL {t1/1e6:.2f}M -> {t2/1e6:.2f}M  {(t2-t1)/t1*100:+.2f}%")
print("--- 绑定点 5 rep min ---")
for b in ["deliver_v4", "deliver_v5"]:
    r = mh.measure(c, b, "fft_killer_00", 5, ev="cycles,instructions")
    print(b, r)
json.dump({k: {c2: v2["cycles"] for c2, v2 in v.items()} for k, v in out.items()},
          open(r"E:\lc_boost\work\vm_mulhex_v5.json", "w"), indent=1)
c.close()
