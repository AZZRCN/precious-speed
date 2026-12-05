import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
s = open(r"E:\lc_boost\work\md_v3.cpp", encoding="utf-8").read()
hdr = """/**
 * MUL_DEC v3 (2026-12-05, 基于 AZZRCN 的 MUL.CPP)
 *
 * 唯一改动: 不平衡乘法路径（AVX2, operator*= 里 other.length >= UnbalancedThreshold 那条）
 *   的 chunk 从 `other.length` 改为 `1 << (log2(other.length-1)+1)`（>= other.length 的最小 2 的幂），
 *   并把 cachedSecond 的尾部清零起点从 chunkSize 改成 other.length。
 *
 * 原理: transformLength = 2*chunkSize 在 chunkSize 是 2 的幂时正好是 2 的幂（填充率 1.0，原为 0.763），
 *   且每个 chunk 装更多 limb ⇒ chunk 数量减少 25~31% ⇒ 同比例减少 FFT 次数。
 *
 * 实测 (VM, 铁律 flag, 5 rep min, 干净环境):
 *   large_small_00  cycles 86.05M -> 79.80M (-7.26%)   instructions 241.2M -> 218.2M (-9.54%)
 *   max_max_06 / max_max_07 / fft_killer_01            中性 (-0.86% / -1.17% / -0.17%)
 *   21/21 逐字节 AC
 *
 * 注: 平衡路径（2M×2M）不走这段代码（它走 Karatsuba 折半，填充率 0.954），所以不受影响/无可调空间。
 */
"""
open(r"E:\lc_boost\deliver\MUL_DEC_v3.cpp", "w", encoding="utf-8").write(hdr + s)
put(c, r"E:\lc_boost\deliver\MUL_DEC_v3.cpp", f"{R}/src/deliver_dec_v3.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/deliver_dec_v3 src/deliver_dec_v3.cpp 2>&1 | grep -E "error" | head -3; ls bin/deliver_dec_v3 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-30:])
names = run(c, f"cd {R} && ls cases_md/*.in | sed 's#cases_md/##;s#\\.in$##'")[1].split()
bad = []
for nm in names:
    rc, o, e = run(c, f"cd {R} && ./bin/deliver_dec_v3 < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o:
        bad.append(nm)
print(f"deliver AC {len(names)-len(bad)}/{len(names)} bad={bad}")
import os
print("bytes", os.path.getsize(r"E:\lc_boost\deliver\MUL_DEC_v3.cpp"))
c.close()
