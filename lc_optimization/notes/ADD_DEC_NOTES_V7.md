# ADD_DEC v7：干净重写版（无大数库，2026-12-05）

## 是什么
`deliver/ADD_DEC_v7.cpp`：**633 行 / 29.3KB**，完全独立（无 `hint::Integer`、无 FFT/除法死代码、
无 libstdc++）。结构：
- **mmap 输入 + 1 页 prologue**（token 前 16B / 输入末尾 64B 可安全越界读）
- **双窗口扫描**：一行一次取 `\n` / `' '` / `'-'` 三组掩码，>64B 行用 `vpmaxub` 32B SIMD 扫描
- **快路径 ≤18 位**：`decParse2`（两 token 合一条 256-bit madd 链）+ 定点数 17–18 位补偿 + `writeI64Fast`
- **长路径 >18 位**：base-10^4 limb（uint32）进位/借位链 + 4 位查表输出（零除法）
- 缓冲区 `mmap + MADV_HUGEPAGE`

## 相对上一版的缩减
| | v6h（混合版） | **v7（干净版）** |
|---|---|---|
| 源码 | 206 KB / 4800+ 行（含 199KB 原件骨架） | **29.3 KB / 633 行（−86%）** |
| 二进制 | 137 KB | **62.5 KB（−54%）** |
| 依赖 | libc（Integer 仍在源码里） | **仅 libc，无 Integer/FFT/除法代码** |
| 大数库 | `hint::Integer` 仍参与编译 | **完全没有** |

## 性能（15 轮交错 A/B，small_00）
| 版本 | small_00 cycles | branch-misses |
|---|---|---|
| v5final（终版 v5） | 17.963M | 61.2k |
| v6h | 17.843M | 61.3k |
| **v7** | **17.757M** | 61.4k |

全 case（每点 3–5 rep min）：
| case | v5 | v6h | **v7** |
|---|---|---|---|
| small_00 | 17.96M | 17.84M | **17.76M** |
| max_max_00 | 15.16M | 12.00M | **11.93M** |
| large_00 | 11.82M | 11.09M | **10.94M** |
| large_small_00 | 16.06M | 14.75M | **12.76M** |
| medium_00 | 12.43M | 11.39M | **11.32M** |
| sum_zero_00 | 11.98M | 11.77M | **11.73M** |
| carry_chain_00 | 11.10M | 9.29M | **9.36M**（9 轮 A/B: 9.36 vs 9.51，v7 更快） |

→ **干净版在所有点都不慢于混合版，small_00 还是三者最快**。

## 验收（全过）
- **22/22 逐字节 AC**（文件重定向 + `cat |` 管道两种模式，从 `deliver/ADD_DEC_v7.cpp` 重编）。
- **七组对抗 × {v7, adddec_orig} × 两模式 + Python 大整数 oracle = 116 次运行 0 不一致**。
- `ldd` 只有 vdso/libc/ld；`nm -u | grep GLIBCXX|CXXABI` → 无。

## 备注：16.5M 的 if-conversion 目标
v7 的快路径沿用 v12 时代的**无分支 17–18 位补偿**（`la16/lb16` cmov + 掩码补偿），
这正是 v5 反汇编里 `movabs + cmovle` 的形状，因此 branch-misses 保持 61k（而不是纯 v6 的 139k）。
但"去掉补偿"的理想值（v6t1 = 15.62M）是错误的输出，**正确实现必须付补偿**，
所以 16.5M 目标不可达；v7 的 17.76M 是这条路的极限附近。
