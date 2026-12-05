import sys, json
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run, put

R = "/home/azzr/lc"
c = mh.connect()

# 生成交付件 (v8 + 头部注释)
src = open(r"E:\lc_boost\work\v8.cpp", encoding="utf-8").read()
hdr_old = """// HEX multiplication v3  (2026-12-04, 在 v2 基础上的 7 处实测修改; 全部 23 点逐字节 AC)"""
assert hdr_old in src
hdr_new = """// HEX multiplication v4  (2026-12-04, 在 v3 基础上再 -4.9%; 全部 23 点逐字节 AC)
//  v4 相对 v3 的两处改动:
//   8) 去掉 libstdc++ 依赖: std::vector/std::complex/std::polar -> 静态数组 + libm cos/sin。
//      ldd 从 4 个库降到 2 个 (libm/libc), 进程启动 3.31M -> 1.54M cycles (实测),
//      绑定点直接 -1.77M cycles (-3.2%)。这是纯固定开销, 与数据规模无关。
//   9) 输入 mmap 加 MAP_POPULATE: 文件页一次性建 PTE, 少 180 次零散缺页 (-0.7~0.9%)。
//
// HEX multiplication v3  (2026-12-04, 在 v2 基础上的 7 处实测修改; 全部 23 点逐字节 AC)"""
src = src.replace(hdr_old, hdr_new, 1)
open(r"E:\lc_boost\deliver\MUL_HEX_v4.cpp", "w", encoding="utf-8").write(src)
print("wrote deliver/MUL_HEX_v4.cpp")

mh.build(c, r"E:\lc_boost\deliver\MUL_HEX_v4.cpp", "deliver_v4")
mh.check(c, "deliver_v4")
for case in ["fft_killer_00", "small_00", "example_00"]:
    rc, o, e = run(c, f"cd {R} && cat cases_mh/{case}.in | ./bin/deliver_v4 > /tmp/q.txt 2>/dev/null; "
                      f"cmp -s /tmp/q.txt cases_mh/{case}.out && echo PIPE_OK || echo PIPE_BAD")
    print(case, o.strip())

print("--- v3 vs v4, 5 rep min ---")
for case in ["fft_killer_00", "max_max_00"]:
    for b in ["deliver_v3", "deliver_v4"]:
        r = mh.measure(c, b, case, 5, ev="cycles,instructions,branch-misses,page-faults")
        print(f"{case:14s} {b:11s} " + " ".join(f"{k}={v:,}" for k, v in sorted(r.items())))
c.close()
