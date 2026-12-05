import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
s = open(r"E:\lc_boost\work\md_v6.cpp", encoding="utf-8").read()
hdr = """/**
 * MUL_DEC v6 (2026-12-05, 基于 v3；v4 因 MLE 作废、v5 只是去 libstdc++)
 *
 * 改动: `UnsignedInteger::construct` 的十进制解析主循环 —— 从「8 字符/次 + 4 次查表」
 *   改为「16 字符/次 SIMD」：
 *     vpsubb '0' -> vpmaddubsw[10,1] (2位组) -> vpmadd[100,1] (4位组)
 *       -> vpackusdw -> vpmadd[10000,1] (8位组 = base-1e8 limb)
 *   尾部（stringLength & 7 前导 + 不足 16 字符）仍走原算法。
 *
 * 注意 MUL_DEC 的 limb 是 **base-1e8 + uint32_t**（不同于 DIV_DEC 的 1e4 + uint16），
 * 所以 8 位组正好是一个 limb，**无需除法**。
 *
 * 实测 (VM, 铁律 flag, 5 rep min, 21/21 逐字节 AC):
 *   max_max_06     84.17M -> 82.76M (-1.67%)
 *   fft_killer_01  84.40M -> 83.08M (-1.56%)
 *   large_small_00 86.29M -> 78.32M (-9.24%, 含 v3 的 chunk 收益)
 *   max_max_00     83.87M -> 83.29M (-0.69%)
 *   峰值内存 36.8MB (远低于 1024MiB)
 *   instructions 204.4M -> 201.8M (-1.3%) => 解析循环部分占比低于预估的 70%
 *
 * 调试记录: 首版 21 点里 19 个 BAD，用 16 位用例定位到「每 16 字符内两个 limb 顺序反了」
 *   （输出 90123456 12345678 而非 12345678 90123456），交换两条 store 后全过。
 */
"""
open(r"E:\lc_boost\deliver\MUL_DEC_v6.cpp", "w", encoding="utf-8").write(hdr + s)
put(c, r"E:\lc_boost\deliver\MUL_DEC_v6.cpp", f"{R}/src/deliver_dec_v6.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/deliver_dec_v6 src/deliver_dec_v6.cpp 2>&1|grep error|head -3; ls bin/deliver_dec_v6 2>/dev/null && echo OK', timeout=1800)
print("deliver build:", o.strip()[-16:])
names = run(c, f"cd {R}/cases_md && ls *.in | sed s/.in$//")[1].split()
bad = []
mx = 0
for nm in names:
    rc, o2, e2 = run(c, f"cd {R} && /usr/bin/time -v ./bin/deliver_dec_v6 < cases_md/{nm}.in > /tmp/o.txt 2>/tmp/tv.txt; grep 'Maximum resident' /tmp/tv.txt; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o2:
        bad.append(nm)
    for line in o2.splitlines():
        if "Maximum resident" in line:
            mx = max(mx, int(line.split(":")[1].strip()))
print(f"deliver AC {len(names)-len(bad)}/{len(names)} bad={bad}  峰值内存 max={mx/1024:.1f} MB")

p = r"E:\lc_boost\DEC_NOTES.md"
t = open(p, encoding="utf-8").read()
t += """

## 98. SIMD 解析落地：MUL_DEC v6（21/21 AC，max_max_06 −1.67%）——**交付**

### 改动
`UnsignedInteger::construct` 的解析主循环：8 字符/次 + 4 次查表 → **16 字符/次 SIMD**：
`vpsubb '0'` → `vpmaddubsw[10,1]`（2位组）→ `vpmadd[100,1]`（4位组）→ `vpackusdw` → `vpmadd[10000,1]`（8位组 = base-1e8 limb）。
尾部（`stringLength & 7` 前导 + 不足 16 字符）仍走原算法。

### 关键前提（这轮最重要的发现）
**MUL_DEC 的 limb 是 base-1e8 + uint32_t**（`length = (len+7)>>3`），不是 DIV_DEC 的 1e4 + uint16
⇒ 8 位十进制组正好是一个 limb，**不需要除法**，SIMD 链可以 5 条指令出 2 个 limb。

### 实测（5 rep min）
| case | v3 基准 | **v6** | Δ | IPC |
|---|---|---|---|---|
| max_max_06 | 84.17M | **82.76M** | **−1.67%** | 2.43 → 2.44 |
| fft_killer_01 | 84.40M | 83.08M | −1.56% | 2.42 → 2.43 |
| large_small_00 | 86.29M | 78.32M | −9.24%（含 v3 chunk 收益） | 2.80 → 2.75 |
| max_max_00 | 83.87M | 83.29M | −0.69% | 2.44 → 2.42 |
| instructions | 204.4M | 201.8M | −1.3% | |
| 峰值内存 | — | **36.8MB** | 安全 | |

### 调试记录（值得记）
首版 21 点里 **19 个 BAD**；用 16 位用例（`1234567890123456 × 1`）对比原始版，
发现输出 `90123456 12345678` 而正确是 `12345678 90123456` ⇒ **每 16 字符块内两个 limb 顺序反了**
（`p8` 的低 32 位对应前 8 字符）。交换两条 store 后 **21/21 AC** ✓。

### 收益为什么只有 1.6% 而不是预估的 8-10%
解析占 cycles 16.07%，但其中**循环部分只占约 15%**（其余是 token 扫描、函数调用、`length` 计算、
DigitAllocator 分配），SIMD 化只优化了循环 ⇒ −1.3% instructions ⇒ −1.6% cycles。
**教训：采样占比 ≠ 可优化占比**，必须先看函数内部构成（这次是用 16 位用例二分定位才看清楚的）。

### 交付
**`deliver/MUL_DEC_v6.cpp`**（21/21 AC、峰值 36.8MB、max_max_06 −1.67%）。
v3 仍是记录版本（0.025）；v6 是"确定更快一点"的版本，**建议提交 v6**（风险已由 21 点 AC + 峰值内存覆盖）。
"""
open(p, "w", encoding="utf-8").write(t)
print("notes lines", len(t.splitlines()))
c.close()
