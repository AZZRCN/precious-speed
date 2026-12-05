import sys
p = r"E:\lc_boost\DIVHEX_NOTES.md"
s = open(p, encoding="utf-8").read()

# 1) 首屏加"uop 账教训"
anchor = "> **re/im 全局布局已评估并封存"
assert anchor in s
LESSON = r'''> **⚠️ 方法论教训（2026-12-05，比收益本身值钱）：源码层数 uop 会被 `-O2` 的固定开销打脸。**
> 我按源码数出 interleaved 蝶形 32 uops / re/im 24 uops（每 8 复数）⇒ 预测 **−25%**；
> 独立 harness 用 `perf instructions` 实测只有 **−9.22%**（8.7799 → 7.9706 ins/复数）。
> 原因：两个循环都带大量**与布局无关、按每复数摊销**的地址计算/寄存器搬运/循环开销
> （实测每次迭代 ~70 条 vs 源码 uop 计数 ~32），把纯 ALU 的节省稀释掉了。
> **规则：这类"每复数固定开销大"的内核，判据只能用 `perf stat -e instructions` 的实测对比，
> 不许用源码 uop 计数或 callgrind 之外的静态推算。**
> （re/im 变换本身已验**逐位精确**，失败只在收益量级。）
'''
s = s.replace(anchor, LESSON + anchor, 1)

# 2) 追加 §14 harness 用法（给 MUL_HEX 复用）
s = s.rstrip() + r'''

---

## 13.5 / 14. 蝶形/点乘 harness 用法（MUL_HEX 可直接复用同一方法）

### 为什么有它
判据必须是 **`perf stat -e instructions` 的确定性实测**（同 binary 同输入抖动 0.03%），
因为本机 cycles 噪声可达 ±10~38%（见 §0 定标）。harness 把"蝶形本体"从 bignum 链路里剥出来，
让"换布局/换实现"的 uop 变化能被干净地量到。

### 文件
- `work/bench_bf.cpp` —— 三个变体，同一份源码靠 `-DVER` 切：
  - `-DVER=0` **interleaved** 蝶形（= v4 的 `bf2Fwd/bf2Inv` 内循环）
  - `-DVER=1` **全局 re/im** 蝶形（数组本身分离，零转换）
  - `-DVER=2` re/im 蝶形 + **每次调用前后做 de-interleave / re-interleave**（模拟"只改蝶形"的局部化方案）
- `work/bench_bf_run.py` —— 负责编译三个变体、跑 `perf`、做 q 扫描（分离"每次调用固定开销"与"每复数边际成本"）

### 用法
```bash
# 编译三个变体
for v in 0 1 2; do g++ -O2 -std=gnu++23 -march=znver3 -DVER=$v -o bin/bf$v src/bench_bf.cpp; done
# 正确性自检（interleaved 路径 vs re/im 路径必须逐位相同）
SELFCHK=1 ./bin/bf1        # 打印 "selfcheck q=...: BITWISE IDENTICAL"
# 边际成本（q 越大越接近纯循环；q=4096 + reps=4000 已足够）
taskset -c 0 perf stat -e instructions,cycles -x, -- ./bin/bf0 4096 4000
taskset -c 0 perf stat -e instructions,cycles -x, -- ./bin/bf1 4096 4000
# 单位: ins / 复数（fwd+inv 一对）
```
**报告的三个数**：`ins/复数`、`cyc/复数`、以及 `VER=2` 相对 `VER=0`（= 局部化方案是否值得）。
`VER=2 / VER=1 − 1` 就是"进出各一次转换"的净代价（本轮实测 12.478 / 7.971 = **+56.6%**，
即转换本身约 4.5 ins/复数，占一个 2^17 变换的 ~7%）。

### 实测基线（本轮，可作 MUL_HEX 的对照锚点）
| 变体 | ins/复数 | cyc/复数 |
|---|---|---|
| VER=0 interleaved | 8.7799 | 2.516 |
| VER=1 re/im（零转换） | 7.9706（−9.22%） | 2.231（−11.3%） |
| VER=2 re/im + 每次调用转换 | 12.4780（+42.1%） | 6.990 |

### 移植到别的题（如 MUL_HEX 的候选 4）
1. 把目标题里的蝶形（或点乘）函数**原样复制**进 harness 的 VER=0 分支；
2. 在 VER=1 分支写你想要的布局/实现版本（数组布局按你的设计，不要迁就调用方）；
3. **务必先让 `SELFCHK` 逐位相同**再比 instructions —— 本轮 re/im 就是先证了逐位精确，
   才敢说"失败只在收益量级"；
4. 判据：`VER=1 / VER=0 − 1` 在 **q=4096、reps=4000** 下稳定即可（本轮三次重复同一数字）。
   若 `VER=2`（局部化）本身就 >0%，说明该改动**必须全链迁移**才知道值不值。
5. 注意：`VER=2` 的转换是"每次调用一次"，在真实变换里应按"每变换一次"摊销
   （一个长度 2^17 变换约 8.5 级蝶形），换算见 §10.3。

### 本轮顺带的方法论结论
- **源码 uop 计数不可信**：同一段循环，源码 32 uops，`-O2` 实测 ~70 条指令。
- **静态汇编计数也不完全可信**：`bf2Fwd_i` 静态 67 条、`bf2Fwd_r` 93 条，
  按"每复数"折算会得出 −30%，但动态实测是 −9.22%（静态尺寸没算循环执行次数/展开差异）。
  → **只有 `perf stat` 的动态指令数是判据。**
'''
open(p, "w", encoding="utf-8").write(s)
print("notes updated")
