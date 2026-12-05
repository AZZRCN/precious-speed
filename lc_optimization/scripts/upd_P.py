p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
add = """
## P. DEC 夜间最终收口（2026-12-05 22:30）
| 题 | 交付 | 今晚进展 |
|---|---|---|
| **ADD_DEC** | **`ADD_DEC_v10.cpp`** | 26.54M → **16.70-17.03M（-37%）**；IPC 2.52；代码 206KB→31.4KB；最大 case `max_max_00` 15.2M→**9.80M（-36%）** |
| **MUL_DEC** | **`MUL_DEC_v6.cpp`** | 绑定点 `max_max_06` 84.17M → **82.76M（-1.67%）**；v3 的 chunk 优化让 `large_small_00` 0.025→**0.023**；峰值内存 36MB |
| **DIV_DEC** | 原版 | 十方向全查，第二名 0.105（**领先 262%**） |

**ADD_DEC 三项关键改动**：① 干净重写 633 行（无大数库）② **四条并行定点除法**（链深 4→2，来自 Lemire 2025 itoa 论文）③ **store 地址链解耦**（d 前置）。
**MUL_DEC 两项**：① chunkSize 2 的幂化（FFT 次数 -24%）② **SIMD 十进制解析**（16 字符 → 2 个 base-1e8 limb）。

**夜间新增方法论（都是真金）**：
1. **采样归因**：`perf record -e cycles:u -c 1200` × 500 次进程 + `perf annotate` → 指令级热点（ADD_DEC 靠它定位 `lea` 指针链，拿到 IPC 2.21→2.52）
2. **采样占比 ≠ 可优化占比**（MUL_DEC：解析标称 16%，循环只占其中 15%）
3. **符号级 perf 采样会高估被内联的函数**（MUL_DEC：符号采样说 16%，rdtsc 插桩实测 **6.9%** —— `construct`/`DigitAllocator` 被内联算到了调用者头上）。**要精确定量分区，用 rdtsc 插桩**
4. **cycles 口径 vs instructions 口径能差一倍**（MUL_DEC 的 FFT：instructions 77-83%，cycles 只有 46.4% —— FFT cache-resident、IPC 高）
5. **均衡点识别**：相反方向都变慢 ⇒ 当前配置最优（ADD_DEC 的两例批处理：outline +6.2%、单例 +17.4%）

"""
s = s.replace("## A. 当前状态（每轮更新）", add + "## A. 当前状态（每轮更新）")
open(p, "w", encoding="utf-8").write(s)
print("ok")
