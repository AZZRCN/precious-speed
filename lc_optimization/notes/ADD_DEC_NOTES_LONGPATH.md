# ADD_DEC：长行路径（max_max_03）优化尝试（2026-12-05 深夜）

## 先 profiling（`perf record -e cycles:u`，120 次进程）
max_max_03 = 12.2M cycles：
| 符号 | 占比 |
|---|---|
| **parseLimbs** | **29.1%** |
| emitLong（addLimbs+formatLimbs） | 12.7% |
| adSlowLine（两趟 4MB SIMD 扫描） | 11.2% |
| syscall / 内核（write、缺页） | ~15% |
| libc 杂项 | ~5% |

## 试过的两项

### 1) parseLimbs 展开（32 位/迭代）
| 版本 | max_max_03（9 轮交错 A/B） | instructions |
|---|---|---|
| v10（16 位/迭代，SSE） | **10.009M** | 19.07M |
| v13（AVX2 32 位/迭代） | 11.875M（**+18.6%**） | 17.45M |
| v13b（SSE 2× 展开） | 11.868M（**+18.6%**） | 17.95M |

**两者都慢 18.6%**，尽管指令少 1.1~1.6M。内存流式解析（4MB）上，把每迭代的 load/store 加宽
只会加重 store buffer / 跨 cache line 的代价，ILP 收益为负。**否决。**

### 2) 最后一行跳过换行扫描（v14）
`adSlowLine(tleft)`：`tleft==1` 时 `inl = iEnd - p - (iEnd[-1]=='\n')`，省掉一趟 4MB SIMD 扫描。
- l1 misses **532k → 500k**（确实少了一趟扫描）✓
- 但 cycles 结果互相矛盾：max_max_03 −4.3%，**max_max_00 +12%**，**small_00 +2.8%**
 （small_00 的快路径代码一字未改，纯粹是二进制布局漂移 —— 这台 VM 对 max_max 的噪声 ±15%）
- **不交付**：无法证明净收益，而 small_00 是绑定点，不能冒 +2.8% 的险。

## 结论
- 长行路径的 29% 在 `parseLimbs`，而它的两种展开都被实测否决（+18.6%）；
  剩下 ~15% 是内核/系统调用地板（4MB 输入缺页 + 2MB 输出 write）。
- **max_max_03 的 −20% 目标没有达成**（最好的一次是 v14 的 −4.3%，且不可复现）。
- 交付保持 **`deliver/ADD_DEC_v10.cpp`**。

## 给下一轮的建议（如还要做）
- 长行路径要再降只能改**算法**：`parseLimbs` 是"ASCII→base-1e4 limb"的转换，29% 的成本里
  大部分是 4MB 的顺序读 + 16B/次的 load。可以试**一次性把整行转成 8-bit 数字再打包**，
  或用 `vpmaddubsw` 的 255 限制之外的方案 —— 但 v13/v13b 已经说明"加宽每次处理量"在这条路径上是负收益。
- 短行路径（small_00）的余量已由 I/O 地板（4.37M / 26%）界定，纯计算 12.3M，
  热点（除法 12.6%、表载入 10%、prefetch 8.9%、spill 6%）都已有实测否决的替代。
