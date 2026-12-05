import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run

R = "/home/azzr/lc"
c = mh.connect()

src = open(r"E:\lc_boost\work\v6.cpp", encoding="utf-8").read()
old = [l for l in src.splitlines() if l.startswith("// HEX multiplication v4")][0]
assert old in src
new = """// HEX multiplication v6  (2026-12-04, 在 v5 基础上: 工作集再减 2 MiB + FTZ/DAZ)
//  11) A/B 与 Rr **生命周期不重叠**: parse -> split 用完 A/B 就死, Rr 在 merge 才写。
//      FFT 路径直接把乘积写回 A/B 所在的那块 2 MiB (AB), 于是独立的 Rr 大页在绑定点上
//      完全不被触碰 -> 少一次 2 MiB 大页清零。实测 fk -0.64% / mm -0.72% / large_small -1.62%。
//      (小路径 mul_bf 三者同时在用, 仍走独立 Rr。)
//  12) main 开头置 FTZ|DAZ (MXCSR 0x8040): 实测本负载无 denormal, 属于零成本防御。
//
// HEX multiplication v6  (2026-12-04, 在 v5 基础上: 工作集再减 2 MiB + FTZ/DAZ)"""
src = src.replace(old, new, 1)
open(r"E:\lc_boost\deliver\MUL_HEX_v6.cpp", "w", encoding="utf-8").write(src)
print("wrote deliver/MUL_HEX_v6.cpp")

mh.build(c, r"E:\lc_boost\deliver\MUL_HEX_v6.cpp", "deliver_v6")
mh.check(c, "deliver_v6")
for case in ["fft_killer_00", "max_max_00", "large_00"]:
    rc, o, e = run(c, f"cd {R} && cat cases_mh/{case}.in | ./bin/deliver_v6 > /tmp/q.txt 2>/dev/null; "
                      f"cmp -s /tmp/q.txt cases_mh/{case}.out && echo PIPE_OK || echo PIPE_BAD")
    print(case, o.strip())
print("--- 绑定点 5 rep min: v5 vs v6 ---")
for b in ["deliver_v5", "deliver_v6"]:
    print(b, mh.measure(c, b, "fft_killer_00", 5, ev="cycles,instructions,page-faults"))
print("--- 内核账: v6 的 user/kernel 拆分 ---")
best = {}
for i in range(4):
    r = mh.measure(c, "deliver_v6", "fft_killer_00", 1, ev="cycles:u,cycles:k,page-faults")
    for k, v in r.items(): best[k] = min(best.get(k, 1 << 62), v)
print(best)
c.close()
