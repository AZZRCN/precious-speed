p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
add = """
## I. 六题战况（2026-12-05 02:45）
| 题 | 我们 | 对手/第二 | 余量 | 交付 | 备注 |
|---|---|---|---|---|---|
| ADD_HEX | **0.004** | 0.005 | +25% | ADD_HEX_v31.cpp | 已夺榜；零计算探针证明 4ms 是 I/O 地板 |
| MUL_HEX | **0.015** | 0.016 | +6.7% | MUL_HEX_v6b.cpp | 已夺榜；单核 48.49M，多线程实验证明内存墙 |
| DIV_HEX | 0.028 | 0.028 | 0 | DIV_HEX_v4.cpp | 多线程原型中（2 线程 1.18× 上限） |
| ADD_DEC | 0.007 | 0.013 | +86% | 未动 | 原版已强 |
| MUL_DEC | 0.025 | 0.026 | +4%→**+8%** | **MUL_DEC_v2.cpp** | 堆 THP 化 −6.77%，21/21 AC |
| DIV_DEC | 0.029 | 0.030 | +3.4% | 待 v2 | `absSubMul1` 占 58.6%，AVX2 化中 |

**基线纠错记录**：MUL_DEC 早期测的 188.8M 实为 **89M**（污染 2.1×）；DIV_DEC 的 121.1M 实为 **132.3M**。→ **任何历史 cycles 数字在使用前必须 `pkill` 后重测。**

**DEC 三题的关键事实**：THP / mmap 输入 / 预取 **原版都已做满**（DIV_DEC 缺页仅 212）。DEC 的余量不在 I/O，在 16-bit limb 的乘减 kernel。

"""
s = s.replace("## A. 当前状态（每轮更新）", add + "## A. 当前状态（每轮更新）")
open(p, "w", encoding="utf-8").write(s)
print("ok")
