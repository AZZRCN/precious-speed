p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
final = """
## G. 夜间终态（2026-12-05 01:00）
| 题 | 交付 | 实测 | 验证 | 竞品 |
|---|---|---|---|---|
| ADD_HEX | `deliver/ADD_HEX_v31.cpp` | small_00 11.30M cyc | 24/24 AC + 管道 | 我们 0.004 / Ausp3x 0.005 → **已第 1** |
| MUL_HEX | `deliver/MUL_HEX_v6.cpp` | fft_killer_00 52.36M cyc（v2 的 -17.2%） | 23/23 AC + 管道 + 六组对抗逐字节 | 0.016 并列（真实 15ms vs 他 16ms） |
| DIV_HEX | `deliver/DIV_HEX_v4.cpp` | 28 点最大 243.10Mi 指令 | 28/28 AC + 管道 + 84 case 三二进制对抗逐字节 | 他 0.028，待提交验证 |

**勿提交**：`DIV_HEX_v3.cpp`（已证精度 bug）。
**已放弃**：radix-8（+41%，常数 twiddle hoisting 只在 q 大时划算，最内层需 bf2Fwd 式融合蝶形）；re/im FFT（VM 噪声极差 38.7%，2-5% 收益不可测）。
**下次继续的入口**：DIVHEX_NOTES 第 10 节（re/im 最小改法，等 VM 安静窗口）；MULHEX_NOTES §49-52（radix-8 失败结论）。

"""
s = s.replace("## A. 当前状态（每轮更新）", final + "## A. 当前状态（每轮更新）")
open(p, "w", encoding="utf-8").write(s)
print("ok")
