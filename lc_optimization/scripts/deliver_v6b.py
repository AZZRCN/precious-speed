import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run

R = "/home/azzr/lc"
c = mh.connect()
src = open(r"E:\lc_boost\work\v6b.cpp", encoding="utf-8").read()
old = "// HEX multiplication v6  (2026-12-04, 在 v5 基础上: 工作集再减 2 MiB + FTZ/DAZ)"
assert old in src
new = """// HEX multiplication v6b  (2026-12-05, 在 v6 基础上: split_b2 的 k=14 digit 提取向量化)
//  13) split_b2 的 digit 提取由"每 digit 移位/掩码/cvt/store"(约 21 条/4 digit) 改为
//      一次 vpsrlvq 取 4 个移位副本 + 掩码 + permutevar8x32 打包 + 一条 cvtepi32_pd,
//      约 9 条/4 digit。instructions 140.82M -> 139.22M (-1.1%), cycles median -1.04% (9 rep 交错)。
//      23/23 逐字节 AC, 输出与 v6 完全一致。
//
// HEX multiplication v6  (2026-12-04, 在 v5 基础上: 工作集再减 2 MiB + FTZ/DAZ)"""
src = src.replace(old, new, 1)
open(r"E:\lc_boost\deliver\MUL_HEX_v6b.cpp", "w", encoding="utf-8").write(src)
print("wrote deliver/MUL_HEX_v6b.cpp")

mh.build(c, r"E:\lc_boost\deliver\MUL_HEX_v6b.cpp", "deliver_v6b")
mh.check(c, "deliver_v6b")
for case in ["fft_killer_00", "max_max_00", "small_00"]:
    rc, o, e = run(c, f"cd {R} && cat cases_mh/{case}.in | ./bin/deliver_v6b > /tmp/q.txt 2>/dev/null; "
                      f"cmp -s /tmp/q.txt cases_mh/{case}.out && echo PIPE_OK || echo PIPE_BAD")
    print(case, o.strip())
print("--- final: v6b 5 rep min ---")
for case in ["fft_killer_00", "max_max_00"]:
    print(case, mh.measure(c, "deliver_v6b", case, 5, ev="cycles,instructions"))
c.close()
