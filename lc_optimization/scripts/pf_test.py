import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
# v6b 原版 (PF_DIST=32) 与 PF_DIST=0
src = open(r"E:\lc_boost\deliver\MUL_HEX_v6b.cpp", encoding="utf-8").read()
import re
print("PF_DIST 出现:", re.findall(r"PF_DIST[^\n]{0,40}", src)[:4])
put(c, r"E:\lc_boost\deliver\MUL_HEX_v6b.cpp", f"{R}/src/hex_pf32.cpp")
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/hex_pf32 src/hex_pf32.cpp 2>&1|grep error|head -3; '
                  f'{CXX} -DPF_DIST=0 -o bin/hex_pf0 src/hex_pf32.cpp 2>&1|grep error|head -3; '
                  f'ls bin/hex_pf32 bin/hex_pf0 2>/dev/null', timeout=900)
print("build:", o.strip()[-60:])

def stat(binary, case):
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions -x, "
                      f"-- ./bin/{binary} < cases_mh/{case}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o + e).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit():
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    return d

print("\n=== PF_DIST=32 vs 0 (5 rep min) ===")
for case in ["fft_killer_00", "max_max_00"]:
    a = stat("hex_pf32", case)
    b = stat("hex_pf0", case)
    ia, ib = a.get("instructions", 0), b.get("instructions", 0)
    ca, cb = a.get("cycles", 0), b.get("cycles", 0)
    print(f"  {case:16s} ins {ia:,} -> {ib:,} ({(ib-ia)/ia*100:+.3f}%)   cyc {ca/1e6:.2f}M -> {cb/1e6:.2f}M ({(cb-ca)/ca*100:+.2f}%)")

# 融合可行性: 统计每个 bs 层配对的槽位数 vs 叶子(512)关系
n = 524288
leaf = 512
inleaf = sum(bs for bs in [2**k for k in range(1, 20)] if bs <= leaf // 2 and 2 * bs <= n)
print(f"\n=== 融合可行性 (n={n}, 叶子={leaf} 槽, 对齐={leaf}) ===")
print(f"  同叶子的配对数 (bs<=256): {inleaf} 槽 = {inleaf/n*100:.4f}% 的数组")
cross = sum(bs for bs in [2**k for k in range(1, 20)] if bs > leaf // 2 and 2 * bs <= n)
print(f"  跨叶子的配对数 (bs>=512): {cross} 槽 = {cross/n*100:.4f}% 的数组")
c.close()
