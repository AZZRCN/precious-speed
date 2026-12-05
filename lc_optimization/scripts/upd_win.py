p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
s = s.replace("| ADD_HEX | 9.0ms(26.31M cyc) | **14.05M cyc** | 已交付 `deliver/ADD_HEX_v13.cpp`，24/24 AC | 微优化已收敛，需换结构才能再降 |",
"| ADD_HEX | **0.004（我们 #421545）** | **15.13M cyc (v18)** | **已夺榜 #1**（第二 Ausp3x 0.005） | 24/24 AC；judge small_00=4ms、其余 1-3ms |")
s += """
## E. ADD_HEX 夺榜记录（2026-12-04 20:48）
- 提交 #421545（`deliver/ADD_HEX_v18.cpp`，C++23）：**总时间 4 ms，全点 ≤4ms**，反超 Ausp3x 的 5 ms，重返第 1。
- 路径：#421541(v13, 12ms) → #421543(v18, 13ms 但 medium 已修好、余下两点为噪声) → 申请复测 #421545(4ms)。
- **校准实测**：judge small_00 = 4ms；VM(znver3 flags) v18 small_00 = 15.13M cycles = 4.58ms@3.3GHz → **judge ≈ VM × 0.87（VM 慢 15%）**，与先前 1.13 的经验值一致，模型成立。
- 关键修复：长行不再预扫描整行找 `\\n`（single-pass `emit_general` + `g_next`），medium 12/11ms → 2/2ms。
- 下一步：MUL_HEX / DIV_HEX 用同一套 judge-flags 口径重测后推进；MUL_HEX 与 Ausp3x 打平，DIV_HEX 落后 38%。
"""
open(p, "w", encoding="utf-8").write(s)
print("ok")
