# Library Checker 六题优化攻坚（2026-12）

对 Library Checker 六道大整数题（ADD/MUL/DIV × HEX/DEC）的完整优化记录。

## 结果（全部榜首）

| 题 | 我们 | 主要对手 | 相对原作者实现 |
|---|---|---|---|
| ADD_HEX | **0.004 s** | Ausp3x 0.005 | -38.7% |
| MUL_HEX | **0.015 s** | Ausp3x 0.016 | -24.0% |
| DIV_HEX | **0.025 s** | Ausp3x 0.028 | -8.4% |
| ADD_DEC | **0.005 s** | 0.007 (origin) | -29% |
| MUL_DEC | **0.025 s** | 0.026 | 绑定点 -5.2% |
| DIV_DEC | **0.029 s** | 0.030 | — |

## 目录

- `solutions/` — 全部方案版本（最终交付件 + 历史版本）
- `notes/` — 实测记录与方法论
  - `QUEUE.md` — 总战况（A–R 节）、70+ 个方向的证否记录、12 条方法论
  - `DEC_NOTES.md` — DEC 三题 2249 行完整记录
  - `MULHEX_NOTES.md` / `DIVHEX_NOTES.md`
  - `DEC_NIGHT_SUMMARY.md` — 夜间攻坚九节总结
  - `ADD_DEC_BRIEF.md` — 交接简报
- `scripts/` — VM 测量与验证脚本（perf/rdtsc/交错 A/B/最终闸门）

## 关键方法论

1. 采样归因：`perf record -c N` × 500 进程 + `annotate`
2. 精确分区：`rdtsc` 插桩（符号级采样会高估内联函数，16% vs 实测 6.9%）
3. 交错 A/B 抗 VM 离群点（±15% 噪声）
4. IPC < 2 → 找依赖链；循环体 >160 条指令 → ROB 限制
5. `judge_ms ≈ cycles/3.5e6 + 1`（EPYC 7B13 max boost 3.54 GHz）
6. CXXABI 符号清零 → 去掉 libstdc++ → 省 2.6M 启动（0.74ms）
