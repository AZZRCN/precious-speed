# ADD_DEC：内嵌 `#pragma GCC optimize` 扫描（2026-12-05 夜，无收益）

## 扫描组合（都加在 `#pragma GCC target` 之前，判题机仍用 `-O2` 编译）
| 变体 | pragma | 22 点 AC | small_00 cycles | instructions |
|---|---|---|---|---|
| **v10（基线，-O2）** | — | **22/22** | **16.815M**（11 轮 A/B） | 42.778M |
| v11o3 | `optimize("O3")` | 22/22 | 17.016M | 42.772M |
| v11o3u | O3 + `unroll-loops` | 22/22 | 17.136M | 42.193M |
| v11o3uv | O3 + unroll + `tree-vectorize` | 22/22 | 17.116M | 42.167M |
| v11o3uf | O3 + unroll + `inline-functions` + `ipa-cp-clone` | 22/22 | 17.068M | 42.181M |

（首轮 5-rep 单测里基线读到 17.639M 是 VM 离群点；11 轮交错 A/B 才是可比口径。）

## 结论
- **全部组合 22 点逐字节 AC 通过**（纯整数，O3 没有改变语义）✓
- **cycles 没有收益**：最好的 v11o3 也比 v10 慢 1.2%，其余 +1.5%；
  unroll/vectorize 只让指令少了 0.6M（-1.4%），但 cycles 反而升 —— 又一次"uop 账 ≠ 延迟账"。
- 原因：热点是**依赖链与内存形状**（除法链、表载入、store 地址），不是循环展开或向量化机会；
  O3 的额外变换只是改变了调度与寄存器分配，没有触及瓶颈。
- **按判据：无收益，不交付 v11；`deliver/ADD_DEC_v10.cpp` 保持。**

## 备注
- `#pragma GCC optimize` 在本 VM 上**不会 CE**（原作者注释里"LC 的 optimize pragma 会 CE"的说法
  在这套 g++ 15 / `-std=gnu++23` 上未复现，编译与运行均正常）—— 但既然无收益，就不冒这个风险。
- 同一方法可让 mulhex 在 MUL_HEX 上试：FFT 那题有真实向量化/展开空间，结论可能不同。
