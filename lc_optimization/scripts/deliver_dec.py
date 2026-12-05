import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
s = open(r"E:\lc_boost\work\md3.cpp", encoding="utf-8").read()
hdr = """/**
 * MUL_DEC v2 (2026-12-05, 基于 AZZRCN 的 MUL.CPP)
 *
 * 唯一改动: 不平衡乘法缓存 cachedFirst/cachedSecond 与平方路径 sqArray 从 `new __m128d[n]()`
 *          改为 detail::allocZeroed() —— 即 mmap(MAP_ANONYMOUS) + 2 MiB 对齐 + madvise(MADV_HUGEPAGE)。
 * 效果 (VM, 铁律 flag, 5 rep min, 21/21 逐字节 AC):
 *   large_small_00  85.75M -> 79.94M (-6.77%)   page-faults 2048 -> 1536
 *   max_max_07 / max_max_00 / fft_killer_00     持平 (+0.01% / -0.01% / -0.82%)
 * 注: 试过 MADV_POPULATE_WRITE(预建页) 反而使非绑定点 +2.3% (预建了未用尾部), 已移除.
 */
"""
# 插在文件最前面 (原文件开头是 /** @file Integer.h ... */ 注释, 再插一个也行)
open(r"E:\lc_boost\deliver\MUL_DEC_v2.cpp", "w", encoding="utf-8").write(hdr + s)
put(c, r"E:\lc_boost\deliver\MUL_DEC_v2.cpp", f"{R}/src/deliver_dec_v2.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/deliver_dec_v2 src/deliver_dec_v2.cpp 2>&1 | grep -E "error" | head -3; ls bin/deliver_dec_v2 2>/dev/null && echo BUILD_OK', timeout=900)
print("build:", o.strip()[-40:])

names = run(c, f"cd {R} && ls cases_md/*.in | sed 's#cases_md/##;s#.in##'")[1].split()
bad = []
for nm in names:
    rc, o, e = run(c, f"cd {R} && ./bin/deliver_dec_v2 < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o:
        bad.append(nm)
print(f"AC {len(names)-len(bad)}/{len(names)} bad={bad}")
rc, o, e = run(c, f"cd {R} && cat cases_md/large_small_00.in | ./bin/deliver_dec_v2 > /tmp/pp.txt 2>/dev/null; cmp -s /tmp/pp.txt cases_md/large_small_00.out && echo PIPE_OK || echo PIPE_BAD")
print(o.strip()[-12:])
c.close()
