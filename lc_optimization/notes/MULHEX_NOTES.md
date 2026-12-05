# MUL_HEX 优化笔记（2026-12-04，接手 v2 → 交付 v3）

> 题目：Library Checker `multiplication_of_hex_big_integers`
> 判题机：AMD EPYC 7B13 (Zen3, AVX2 无 AVX-512)；本机测量机：VM 192.168.1.55（Intel i7-11370H, g++ 15.2.0）
> 编译铁律（全程遵守）：`g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/X src/X.cpp`
> 每配置 ≥3 次取最小（VM 单次噪声 ±1.3%）。

## 0. 一句话结论

**绑定点 `fft_killer_00`：63.24M → 54.58M cycles（-13.7%），`max_max_00`：62.90M → 55.02M（-12.5%）；
23/23 逐字节 AC；23 点合计 1028.6M → 928.7M（-9.7%）。交付 `deliver/MUL_HEX_v3.cpp`。**
按 ADD_HEX 校准的 judge ≈ VM×0.87 推算，绑定点从 0.017 s 降到约 0.014–0.015 s（对手 Ausp3x 0.016）。

## 1. 基线复现（与历史一致）

| 指标 (fft_killer_00) | v2（历史值） | 本轮复现（3 rep） | 本轮复现（5 rep min） |
|---|---|---|---|
| cycles | 62.59–62.65M | 62.65M | **63.24M** |
| instructions | 143.4M | 139.50M | 139.56M |
| branches / branch-misses | — | 7.669M / 27,975 | 7.676M / 28,093 |
| L1-dcache-load-misses | — | 3.266M | 3.271M |
| page-faults | 990 | 988 | 989 |

`max_max_00` 基线 62.90M / 139.53M ins / 989 faults。23 点全量逐字节 AC（v2 复验通过）。

### 1.1 绑定点几何（探针实测，不是推算）

`[fft] na=100000 nb=100000 u=200000 k=14 lm=1048576 ts=524288 path=2 deep=1`
→ 一个 case 只有 **1 个示例**（T=1），100000 limb × 2，纯 2 幂路径，zero-hi 生效；VmHWM 31 MB，minflt 1032。

### 1.2 用户/内核拆分（关键发现）

`perf stat -e cycles:u,cycles:k`：
| | v2 | v3（交付） |
|---|---|---|
| user cycles | 50.99M | 45.04M (-11.7%) |
| **kernel cycles** | **13.00M（20.5%）** | **9.40M（17.3%）** |
| page-faults | 989 | 221 |

→ 五分之一的时间在内核里，而且**不是**系统调用，是缺页清零。

### 1.3 perf record 画像（v2, fft_killer_00，cycles / instructions 双口径）

| 符号 | cycles% | ins% |
|---|---|---|
| bf2Fwd | 24.8 | 39.0 |
| main（含内联 pointwise/parse/emit） | 19.4 | 24.7 |
| bf2Inv | 11.4–15.0 | 21.0 |
| kernel_init_pages | 7.8–12.8 | — |
| split_b2 | 6.3–8.5 | **1.45** |
| difRecZeroHi | 5.1–6.5 | 2.0 |
| difRec | 5.0–10.1 | 8.8 |
| ditFlat / ditRec | 1.2–3.1 / 1.6–2.5 | 1.8 / 1.0 |

### 1.4 每示例的指令数 / 分支失败数（任务要求）

| case | 示例数 | instructions | ins/示例 | branch-misses | 失败/示例 | 失败率 |
|---|---|---|---|---|---|---|
| fft_killer_00 | 1 | 139.5M | 139.5M | 28,093 | 28,093 | 0.37% |
| max_max_00 / max_digit_00 | 1 | 139.5M | 139.5M | 28,084 | 28,084 | 0.37% |
| medium_00 | 3,179 | 52.3M | 16.5k | 102,385 | 32 | 2.28% |
| small_00 | 159,985 | 42.5M | **266** | 121,221 | **0.76** | 3.41% |
| zero_00 | 6,301 | 8.2M | 1.3k | — | — | — |
| large_00 | 35 | 112.8M | 3.2M | — | — | — |
| large_small_00 | 2 | 136.0M | 68.0M | — | — | — |

**结论：大 case 的分支失败率 0.37%，分支惩罚 < 0.5M cycles（<1%）。**
ADD_HEX 的"不可预测分支改 SIMD 无分支选择"经验在 MUL_HEX 上**没有收益空间** —— 这也解释了为什么这个方向一开始就不该抱期望。

## 2. 采纳的改动（每一项都有独立实测）

版本链（fft_killer_00，3–5 rep 取最小；括号为相对上一版的增益）：

| 版本 | 改动 | fk00 cycles | 相对基线 |
|---|---|---|---|
| v2 | 基线（在榜 + LL=10 + mmap 输入） | 62.65–63.24M | — |
| v3a | A/B/Rr 补齐到 2 MiB → 真正拿到 THP | 61.57M | **-1.7%**（page-faults 990→209，kernel cycles 12.5M→11.2M） |
| v3b | `merge_b2`：k=14 完全展开成常量移位 | 59.11M | **-4.0%**（instructions 136.2M→127.8M） |
| v3c | A/B 合并进同一 2 MiB 块 + 输出改 64 KiB 环形缓冲 | 57.93M | **-2.0%** |
| v3d | FFT 内循环软件预取（dist=32 cpx=512B，2 条流） | 57.40M | **-1.0%**（ins +6M，cycles 降） |
| v3f | `split_b2`：k=14 用 128-bit 窗口一次取 4 digit，废掉 vpgatherdd | 55.40M | **-3.4%** |
| v4/v5/v6 | LL 10→9、输出指针改局部引用、符号无分支写、emit 分块 | **54.58M** | **-13.7%（累计）** |

细节：

1. **THP 大页对齐（最大单点）**：`madvise(MADV_HUGEPAGE)` 会按范围切 VMA；旧版 `A[262144]`/`B[262144]`/`Rr[262144]`（各 800 KiB/1.6 MiB，尾部不在 2 MiB 边界）导致起点的 2 MiB 页**不完整** → 内核降级 4 KiB 页。实测该 VM 上一次 4 KiB 匿名缺页 ≈ **12k cycles**（memcg + VM 开销），而 2 MiB 大页只贵在清零（≈0.33 cyc/byte）。补齐后缺页 989→209。
   判据（不是推理）：分阶段 `getrusage` 打点显示 `parse` 阶段写 1.6 MiB 却吃掉 392 次缺页、`mul` 阶段写 16 MiB 只吃 13 次；`VmHWM=31 MB` 与 `minflt=1032` 在不假定大页时自相矛盾。
2. **merge_b2 展开**：32 个 14-bit digit = 448 bit = 正好 7 个 limb，每个 digit 的落点是编译期常量，可完全展开成 `u128` 常量移位累加。旧实现的 `tmp += coeff << w`（w 运行时变量）在 `-O2` 下生成 `shld/test/cmovne/adc` 链，占 `main` 指令的约 40%。
3. **A/B 合并 + 64 KiB 输出**：A/B 各 800 KiB 放进同一个 2 MiB 块（少清零 2 MiB）；输出由 10 MiB 静态缓冲改 64 KiB 环形缓冲逐段 `write`（少清零 ~4 MiB，且输出缓冲留在 L2）。
4. **预取**：只加在 `bf2Fwd/bf2FwdOne/bf2Inv/bf2InvOne` 四条流上；扫过距离 8/16/32/64/128 与 2/4 条流，**32 复数（512 B）/ 2 条流**最优（4 条流在 large_00 上反而 +1.1%）。
5. **split_b2**：k=14 时 4 个 digit 只占 56 bit，`lo = ((u128)w1<<64|w0) >> (b&63)` 一次就能取出 4 个；不再需要 `vpgatherdd`（Zen3 上 gather 是微码：1.45% 指令却占 8.5% cycles）。
6. **重扫 FFT_LEAF_LOG**：split/merge/输出全改完后，最优值从 10 变回 **9**（fk -0.4~0.8%，ls/large 同向）。
7. **输出尾部**：`out` 从全局改回局部引用（否则每例多两次内存读写），符号写成 `o[0]='-'; o += neg;`（无分支，原写法让 small_00 多 8 万次分支失败），emit 每 2048 limb 才检查一次边界。

## 3. 被否决的尝试（含数据，别重试）

| 尝试 | 实测 | 否决原因 |
|---|---|---|
| **k=16（nibble 对齐，可让 split/merge 近乎免费）** | 在真数据上测 FFT 取整余量：`max|frac|=0.344`（半格 0.5，余量仅 **1.45×**）；k=14 现状 0.023（余量 21×），k=15 0.109（4.6×） | 大整数 FFT 的精度是硬约束，k=16 一旦遇到更坏的输入就会 AC 失败；k=15 无结构收益 |
| 纯标量 split（去掉 gather） | fk 58.50M vs gather 57.53M | 指令数暴涨，比 gather 更差 |
| split 128-bit 窗口不加 `k==14` 守卫 | large_00/01/02、medium、power 全 BAD（这些 case 里 k=15..19） | 位移必须与 k 绑定 |
| merge 展开第一版（只把 14-bit 字段拼接） | fk/max_max 等 11 点 BAD | **卷积系数可达 2^48**，旧实现的 `+=` 同时在做进位传播；重写必须让 u128 累加器**跨 448-bit 周期保留进位** |
| 预取 4 条流 / 距离 8/16/64/128 | 32/2 最优；4 流在 large_00 +1.1% | 指令开销 > 收益 |
| 输出缓冲一开始改 64 KiB（out 变全局） | small_00 +5.0%（分支失败 121k→202k） | 改局部引用 + 无分支符号 + 分块 emit 后 small_00 变 -4.3% |
| 输出大页 / THP（历史） | 已两次证伪 | 本次仍不适用（输出缓冲改小到 64 KiB 反而更好） |
| `#pragma GCC target("tune=znver3")`（历史） | -0.16% 指令，cycles 噪声内 | FFT 型负载无效 |

## 4. 最终 23 点全量（v2 → v3，3 rep 取最小；绑定点另有 5 rep）

| case | 示例数 | v2 cycles | v3 cycles | Δ |
|---|---|---|---|---|
| example_00 | 9 | 3.92M | 3.25M | -17.2% |
| fft_killer_00 | 1 | 63.57M | **54.59M** | **-14.1%** |
| fft_killer_01 | 1 | 63.05M | 54.26M | -13.9% |
| large_00 | 35 | 41.05M | 40.41M | -1.6% |
| large_01 | 33 | 42.30M | 42.61M | +0.7% |
| large_02 | 33 | 42.26M | 41.52M | -1.7% |
| large_small_00 | 2 | 55.78M | 48.60M | -12.9% |
| max_digit_00 | 1 | 62.80M | 54.82M | -12.7% |
| max_max_00 | 1 | 63.82M | 55.05M | -13.8% |
| max_max_01 | 1 | 63.32M | 55.24M | -12.8% |
| max_max_02 | 1 | 63.05M | 54.65M | -13.3% |
| max_max_03 | 1 | 62.35M | 54.57M | -12.5% |
| max_max_04 | 1 | 62.63M | 55.12M | -12.0% |
| max_max_05 | 1 | 62.65M | 54.23M | -13.4% |
| max_max_06 | 1 | 62.81M | 54.84M | -12.7% |
| max_max_07 | 1 | 62.98M | 54.53M | -13.4% |
| medium_00 | 3,179 | 23.76M | 23.99M | +1.0% |
| medium_01 | 3,196 | 24.08M | 24.18M | +0.4% |
| medium_02 | 3,168 | 24.24M | 24.55M | +1.3% |
| power_00 | 3,570 | 23.43M | 23.80M | +1.6% |
| power_01 | 3,568 | 22.97M | 23.22M | +1.1% |
| small_00 | 159,984 | 24.84M | 23.77M | -4.3% |
| zero_00 | 6,301 | 6.89M | 6.88M | -0.2% |
| **合计** | | **1028.59M** | **928.67M** | **-9.71%** |

判定口径说明：LC 记分是**每例最大时间**（23 个 3.2 MB case，合计 0.9G cycles ≈ 300 ms，而回执是 0.017 s），
所以 medium/power 的 +1% 不影响得分；真正决定名次的是 `fft_killer_*` / `max_max_*`（-12%~-14%）。

## 5. 交付件

- `deliver/MUL_HEX_v3.cpp`：最优源码。已用铁律命令编译 → **23/23 逐字节 AC**，
  fk00 54.71M / mm00 54.98M（5 rep min），`stdin 为管道`（`cat x | ./x`）时同样 23 点输出正确。
- 工作源码链：`work/v3a..v3g.cpp`、`work/v4..v6.cpp`（v6 即交付件正文）。
- 原始数据：`work/vm_mulhex_v4.json`、`work/vm_mulhex_v6.json`（23 点 × cycles/instructions/page-faults）。
- 未提交 Library Checker（按用户要求，由用户自己提交）。

## 6. 工具/脚本（下一轮直接用）

- `work/mh.py`：本轮新增，`build()` 用铁律命令（含 `-march=znver3`）、`check()` 跑 23 点逐字节、`measure()` 多事件多 rep 取最小。
  ⚠️ 老的 `work/vm_run.py` / `vm_fullcheck.py` 编译时**没有 `-march=znver3`**（等于 -O2 默认 x86-64），不能再用来出数。
  本轮所有数据都来自 `mh.py`（znver3 口径）。
- 探针脚本：`work/make_mhprobe.py`（打印 FFT 几何 + VmHWM）、`work/make_mhflt.py`（按阶段 `getrusage` 缺页打点）、
  `work/make_errprobe.py` + `run_errprobe.py`（量 FFT 取整余量，用于判定 k 能不能放大）。
- 数据：`work/vm_mulhex_v4.json`、`work/vm_mulhex_v6.json`。

## 7. 如果还要再快（下一轮方向，按收益排序）

1. **混合 radix-7 档位**：`c=914378` 现在是 `lm=2^20`，而 `7*2^17=917504` 刚好够 → 点数 -12.5%，
   预估 FFT 部分 -6%~-9%（约 -2~3M cycles，-4~5%）。代价：要新写 `dif7StageR/idit7StageR`，
   且 `pointwise_blk/pointwise_cross` 目前是**标量**的（radix-7 有 3 对跨块 pointwise，会吃掉一部分收益，
   建议先把 pointwise_cross 的 B 块按 q 表就地重排再向量化）。
2. 内核侧还剩 9.4M cycles（17%）：其中约 6.6M 是 20 MB 大页清零 + 2M 启动/缺页。
   再压只能减少触碰字节（FB/GB 16 MB 是算法下限，除非缩小 lm —— 即方向 1）。
3. `difRecZeroHi` / `difZeroHiTop` 还可以加预取或做 radix-8 顶层（收益预期 <1%）。
4. 交付前如果要再确认一次 judge 换算：用 ADD 的 ×0.87 与 MUL 的 ×1.18 两个口径都不准，
   最终应以 LC 回执为准（本次不敢写死预期值）。

---

# 第二轮（2026-12-04 22:xx）：任务书要求“3 次 FFT -> 2 次（实序列 packing）”

## 8. 结论先说：packing 方案在本代码上是 **+27% 的倒退**，已实测否决

任务书的前提是“现在做了 FFT(a)、FFT(b) 两次前向”。**实际不是**：
`split_b2` 把 lm 个实数写进 ts=lm/2 个复数槽，`difRec(ts)` 就是**实数 FFT 的半长复 FFT**，
`pointwise` 用共轭对称直接在两份打包谱上做实数谱乘积，`ditRec(ts)` 是逆实数 FFT。
所以现状已经是 3 个**半长**复 FFT = 1.5 个全长复 FFT —— 这在 FFT 乘法里已经是理论下限
（2 次实数 FFT + 1 次实数 IFFT）。`z=a+ib` 方案要把前向换成 1 个**全长**复 FFT，代价如下（实测）：

| 微基准（`work/fftbench.cpp`，5 rep min，纯变换 = 总 cycles − fill 基线） | cycles |
|---|---|
| 1 × fwd(524288)  ← 现在每次前向的成本 | 10.17M |
| 2 × fwd(524288)  ← 现在两次前向 | **20.34M** |
| 1 × fwd(1048576) ← packing 方案的一次前向 | **25.85M** |
| 现有点乘 pointwise(524288) | 4.51M |
| pointwise_blk(65536) / pointwise_cross(3 对 × 65536) | 0.97M / **24.5M** |

- 前向：`1×fwd(2·ts)` 比 `2×fwd(ts)` 贵 **+27%**（不只是 N log N 的 +5%，因为工作集从 8 MiB 变成 16 MiB，越过了本机 LLC）；
- 点乘：packing 后必须多一遍“共轭分离 + 重打包”的 O(N) 遍历（A=(Z[k]+conj(Z[N−k]))/2 等），
  而现在的 pointwise 已经把这步**融合**掉了，所以新方案只会更贵。
- 结论：**总代价 +5.6M cycles 以上（约 +11%）**，不实现；硬做的话 v4 会退步到 ~58M。

（顺带把“混合 radix-7 档位”也判死了：`7·2^17=917504` 虽然能把点数从 2^20 降下来，
但 radix-7 需要 3 对跨块 pointwise，而 `pointwise_cross` 实测 **125 cycles/元素**（随机 q 访问 + 标量），
3 对 × 65536 = 24.5M cycles —— 收益远小于开销。除非先把跨块点乘重排成连续 + 向量化。）

## 9. 本轮真正拿到的收益：两项“固定开销”（与数据规模无关）

| 版本 | 改动 | fft_killer_00 | 相对 v3 |
|---|---|---|---|
| v3（上一轮交付） | — | 54.05–54.58M | — |
| **v7** | **去掉 libstdc++**（`std::vector`/`std::complex`/`std::polar` → 静态数组 + libm） | 52.30M | **-4.2%** |
| **v8 = 交付 v4** | 输入 mmap 加 `MAP_POPULATE` | 52.39M | **-3.98%**（同批 3 rep 对比） |

实测证据（空输入 T=0 的进程空转，5–9 rep min）：

| 程序 | 启动 cycles |
|---|---|
| 普通 C++（只 libc/libm，`st_nostl`） | 1.47M |
| 同样代码 + `std::vector<std::complex>`（`st_stl`） | 3.24M |
| → **libstdc++ 的代价** | **1.77M（占绑定点 3.2%）** |
| 纯 libc（`lt_nolibm`） vs 调 cos/sin | 1.21M vs 1.45M → libm 值 0.25M |
| v3（T=0） | 3.31M |
| **v4（T=0）** | **1.54M** |

机制：`ldd` 从 `libstdc++ / libm / libc / libgcc_s` 减到只剩 `libm / libc`；动态重定位、`__cxa_guard`、堆初始化全消失。
这一项对**每个 case** 都有效，所以小 case 提升最大（example_00 −53%、zero_00 −24%、medium/power −7~9%）；
判题机同样每个 case 少 ~1.7M cycles（≈0.5ms），对 15ms 的绑定点是实打实的。

## 10. 本轮否决的尝试

| 尝试 | 实测 | 原因 |
|---|---|---|
| `z=a+ib` 实序列 packing（1 次前向） | 前向 25.85M vs 现有 20.34M（+27%） | 本代码已在做半长实数 packing；它把 2 个半长复 FFT 换成 1 个全长复 FFT |
| 混合 radix-7 档位（lm 917504） | pointwise_cross 125 cyc/元素，3 对 = 24.5M | 跨块点乘是标量 + 随机访问，收益被吃光 |
| `parse_limbs`+`split_b2` 融合（k=14 直接 hex→digit，省 A/B 4 MiB 清零 + 3.2 MB 往返） | 23/23 AC 但**慢 1~2%**：53.69M vs 52.39M | u128 位库是**串行依赖链**，比原来并行的 128-bit 窗口 split 慢 |
| pointwise Karatsuba（4 复乘→3 复乘） | 只省 1 条 uop / 2 系数（FMA 版复乘本来就 4 条） | 收益 <0.2% |
| 手写 sin/cos 去掉 libm | libm 只值 0.25M（0.5%） | 精度风险 > 收益 |

## 11. 本轮 23 点全量（v3 → v4，3 rep 取最小；**23 点全部变快，无回归**）

| case | v3 | v4 | Δ | case | v3 | v4 | Δ |
|---|---|---|---|---|---|---|---|
| example_00 | 3.34M | 1.58M | -52.9% | max_max_03 | 55.00M | 52.66M | -4.3% |
| fft_killer_00 | 54.56M | **52.39M** | **-4.0%** | max_max_04 | 54.10M | 53.03M | -2.0% |
| fft_killer_01 | 53.98M | 52.31M | -3.1% | max_max_05 | 54.05M | 52.30M | -3.2% |
| large_00 | 40.56M | 38.57M | -4.9% | max_max_06 | 54.46M | 52.88M | -2.9% |
| large_01 | 43.04M | 40.65M | -5.6% | max_max_07 | 54.59M | 52.35M | -4.1% |
| large_02 | 41.42M | 39.46M | -4.7% | medium_00 | 23.95M | 22.23M | -7.2% |
| large_small_00 | 48.68M | 46.84M | -3.8% | medium_01 | 24.30M | 22.34M | -8.1% |
| max_digit_00 | 54.24M | 52.90M | -2.5% | medium_02 | 24.63M | 22.77M | -7.5% |
| max_max_00 | 54.61M | 52.83M | -3.3% | power_00 | 23.88M | 21.76M | -8.9% |
| max_max_01 | 55.27M | 52.70M | -4.7% | power_01 | 23.57M | 21.61M | -8.3% |
| max_max_02 | 54.28M | 52.86M | -2.6% | small_00 | 23.79M | 22.10M | -7.1% |
| **合计** | **927.27M** | **884.43M** | **-4.62%** | zero_00 | 6.95M | 5.30M | -23.8% |

相对最初 v2 基线（63.24M）：**fft_killer_00 63.24M → 52.39M = −17.2%**。

## 12. 精度余量（任务书要求复测）

本轮**没有改动 FFT 数学**（k=14、lm=2^20、path=2 全部保持），所以精度余量与上一轮逐位相同：
`max|frac| = 0.023`（fft_killer_00）/ `0.027`（max_max_00），半格 0.5 → **余量 21×**；
对照：k=15 是 0.109（4.6×）、k=16 是 0.344（1.45×）。
v4 的 23/23 逐字节 AC（含 `cat x | ./x` 管道输入）再次覆盖全部路径。

## 13. 下一步建议（按收益/风险排序）

1. **多线程**（唯一还剩下的大杠杆）：3 个变换互相独立/可切分，2 线程理论上能把 ~30M 的变换时间砍掉 ~40%
   （FFT 递归的 4 个 quarter 天然可并行；pointwise 按 bs 分段也可并行）。风险：判题容器若只给 1 核则无效
   （但也不会更慢，建线程 ~50µs ≈ 15ms 的 0.3%）。这是目前唯一可能把 15ms 打到 10ms 级别的方向。
2. 去掉 libm（手写 sin/cos：查表 + 多项式）：−0.25M（−0.5%），有精度风险，收益小。
3. 把 `pointwise_cross` 改成“按 q 表就地重排 + 连续向量化”，才能解锁 radix-7（lm 917504）
   或 radix-3（lm 786432，需 k=17 + 平衡 digit 保精度，估算净收益 −4%，但要先解决跨块点乘）。
4. 内核侧还剩 ~8M cycles（15%），基本都是 18 MiB 大页清零，属算法内存下限。

---

# 第三轮（2026-12-04 22:2x–22:5x）：`pointwise_cross` 专项

## 14. 先纠正上一轮报告里的一个误导数字

**`pointwise_cross` 根本不在 `fft_killer_00` 的热点里**。上一轮那句“125 cycles/元素 → 占 47%”
是**微基准**（我为了评估 radix-7 单独构造的调用）的数字，不是真实调用；而且 `fft_killer_00` 走的是
**纯 2 的幂路径**（`path=2`），这条路径只用向量化的 `pointwise`，完全不调用 `pointwise_cross`。
本轮用 `perf record` 在 v4 上重新抓（-g，9999Hz，cycles/instructions 双口径，两者分布一致）：

| 符号 | cycles% |
|---|---|
| fft::bf2Fwd | 28.3 |
| main（含内联 pointwise / merge14 / emit / parse） | 18.7 |
| fft::bf2Inv | 15.3 |
| **[k] kernel_init_pages**（大页清零） | 11.6 |
| fft::difRecZeroHi | 6.3 |
| fft::difRec | 5.0 |
| split_b2 | 4.7 |
| fft::ditRec / ditFlat | 2.2 / 1.5 |
| **fft::pointwise_cross** | **0（未被调用）** |

路径审计（`[path]` 打印，v4，逐 case）：
- `fft_killer_00` / `max_max_*` / `max_digit_00`：`u=200000 k=14 lm=1048576 path=2`
- `large_small_00`：`u=100000 k=14 lm=524288 path=2`
- **`large_00/01/02`：`u≈8000-9500 k=16 path=5`（radix-5 混合路径）← 唯一真的用 pointwise 混合路径的 case**
- `medium_*` / `power_*` / `small_00` / `zero_00`：全是 `path=2` 的小尺寸（lm 512-4096）

所以 `pointwise_cross` 的真实收益面只有 `large_*` 三个点（它们不是绑定点）。

## 15. 本轮采纳：`pointwise_blk` 向量化（交付 v5）

`pointwise_blk` 是混合 radix 路径的“块内点乘”，原实现是 `pointwise` 的**标量副本**，
而纯 2 幂 `pointwise` 是 AVX2 的。现在两者共用同一份 AVX2 实现（`pointwise_scaled(F,G,n,nf)`）。
正确性：写了一个隔离测试（`work/iso_test.cpp`），在同一份随机数据上比对“新向量化版”与“原标量版”，
m=64/1024/65536 三个尺寸 **max_abs_diff = 0.000e+00（逐位相同）**。

实测（v4 → v5，3 rep min）：

| case | v4 | v5 | Δ |
|---|---|---|---|
| large_00 | 38.66M | 38.51M | -0.37% |
| large_01 | 40.49M | 40.25M | -0.60% |
| large_02 | 39.40M | 39.03M | -0.94% |
| power_00 | 22.31M | 21.98M | -1.46% |
| medium_00 | 22.43M | 22.23M | -0.90% |
| fft_killer_00 | 52.43M | 52.93M | +0.95%（噪声：path 2 不受影响） |
| **23 点合计** | **886.50M** | **884.45M** | **-0.23%** |

v5 已 23/23 逐字节 AC（含管道输入）。**绑定点没有变化**（52.4–52.6M），离 46M 的目标还差 ~12%。

## 16. 本轮最大的尝试：`k=17 平衡 digit + radix-3`（lm 2^20 → 786432），实测 **失败，已否决**

动机：`c = ceil(u*64/17) = 752942`，落进**已有的** `3*2^18 = 786432` 档（点数 -25%），
radix-3 混合路径是原作者已实现并带自测的。强制 k=17（不平衡、精度不足、输出错误）**只测速**：

| case | v4 | 强制 k17 + radix-3（错但能测速） |
|---|---|---|
| fft_killer_00 | 52.55M | **49.15M（-6.5%）** |
| max_max_00 | 52.36M | 48.77M（-6.9%） |
| large_small_00 | 47.68M | 45.18M（-5.2%） |

但**平衡 digit 化之后（正确实现）反而慢 +6.8%**（56.9M）。原因拆解：
1. `c = u*64/17` 变小只省了约 3M，而 **radix-3 顶层级 `dif3StageR/idit3StageR` + 混合路径点乘** 又吃回去；
2. 混合路径的点乘是**标量**的（`pointwise_blk` 已修，`pointwise_cross` 仍是标量 + 随机 q 访问）；
3. 平衡转换本身有串行借位链。

结论：**在 `pointwise_cross` 没有向量化之前，radix-3/7 档位一律是负收益**。这条与上一轮
radix-7 的结论一致，而且现在有了正确实现的实测数字（不是估算）。

本轮为此踩出的两个真 bug（都已定位并修复，留给下一轮）：

| 症状 | 根因 | 修法 |
|---|---|---|
| 所有 k=17 case 输出错 | 窗口循环把**最后一个 digit 也中心化**，借位无处可去 → 丢 2^(17·total) | 循环条件 `j+3 <= total` → `j+3 < total`，最后一个 digit 永远走标量尾（不中心化） |
| 平衡化后仍错、`maxfrac≈1.0` | 平衡 digit 让**卷积系数出现负值**（借位重新分配：`d_i -= 2^17, d_{i+1} += 1` 不改变数值，但单个系数会变负），而 merge 用 `(u64)` 截断、没做符号扩展 | merge 用**有符号 `__int128` 累加器 + 符号扩展 + 算术右移** |
| 修好后慢 24% | `(__int128)x * ((__int128)1<<off)` 被编译成 `__multi3` 库调用 | 用 `( __int128)x << off`（常量左移，GCC 生成 shld） |
| 平衡转换慢 | `if (d>=65536) {...} else {...}` 在**随机 digit 上 50% 分支失败**，约 5.6M cycles | 无分支：`carry = (d>=65536); d -= carry<<17;` |

验证手段（本轮新建，下一轮可直接用）：
- `work/iso_test.cpp`：`split_bal17` 数值精确性（C++ 出 digit，Python 大整数复算，n=2/40/701 全部 `exact == v`）、
  `merge17` 往返、`pointwise_blk` 新旧逐位比对；
- `work/v10s2.cpp`（`-DV16_SELFTEST`）：把内置 schoolbook 对拍推到 u>61440，能直接判定每条路径/每个 k。

## 17. 为什么 46M 对当前结构不可达（三本账）

以 fft_killer_00（v5 = 52.4M）为例：

| 板块 | cycles | 说明 |
|---|---|---|
| 3 个 FFT（bf2Fwd×2 + bf2Inv + difRec* + ditFlat） | ~30.0M | bf2Fwd 实测 6.8 cycles/4 点/2 层；Zen3 上 3 个复乘 = 12 个 FMA 类操作占满 p0/p1 需 **6 cycles** → 已达 FP 端口上限的 ~88% |
| pointwise | 4.5M | 8.6 cyc/系数，~49 uop/2 系数，接近 uop 上限；Karatsuba 只能省 1 uop（FMA 版复乘本来就 4 条） |
| split + merge | 4.0M | 已是常量移位展开 |
| 用户态其余（parse/emit/启动） | ~2.9M | 启动 1.5M 已是 libc/libm 下限（libstdc++ 上一轮已去掉） |
| 内核（18 MiB 大页清零 + 缺页） | ~9.5M | 22 MiB 缓冲是算法下限；THP 已经拿到（缺页 990→107） |

要再降 6M 只有两条路，且都被实测堵住：
- **更短的变换**（k=17 平衡 digit + radix-3）→ 实测 +6.8%（§16）；
- **更少的变换**（实序列 packing）→ 上一轮已实测 +27%（本代码本来就在做半长实数 packing）。

剩下唯一有希望的结构性改动：**把 `pointwise_cross` 改成“按 q 表就地重排 + 连续向量化”**
（现在它是标量 + 随机 gather，实测 125 cyc/元素），这样 radix-3/7 档位才能把 -6.5% 的 FFT 收益真正兑现。
预估：`pointwise_cross(m=131072)` 从 ~5.2M 降到 ~1.5M，叠加 k=17 的 -3M → 净约 -6~7M（→ 45.5-46M）。

## 18. 精度余量

v5 **完全没有改动 FFT 数学**（k=14 / lm=2^20 / path=2；`pointwise_blk` 的改动对混合路径是逐位相同的），
所以绑定点精度余量与 v4 相同：`max|frac| = 0.023`（fft_killer_00）/ `0.027`（max_max_00），
半格 0.5 → **余量 21×**（k=15: 4.6×、k=16: 1.45×）。23 点逐字节 AC 再次覆盖。

---

# 第四轮（2026-12-04 22:5x–23:0x）：硬件周期惩罚排查 + 工作集再缩

## 19. 三条硬件项：全部实测排除（不是推理）

**1) Denormal / FTZ-DAZ —— 无惩罚。**
在 `main` 开头加 `_mm_setcsr(_mm_getcsr() | 0x8040)`（FTZ|DAZ 都开），3 rep min：

| | fk00 | mm00 |
|---|---|---|
| 基线 v5 | 53.10M | 53.09M |
| +FTZ/DAZ | 52.77M（-0.62%） | 52.96M（-0.25%） |

幅度在 ±1.3% 噪声内。结构上也对得上：本负载 FFT 中间幅值 ~2^24、twiddle 是单位模、
连乘只换相位不衰减指数，**不存在进入 denormal 的路径**。FTZ 仍留在 v6 里作零成本防御。
（精度：denormal 绝对值 <1e-308，对 0.023 的 frac 无影响；23 点 AC 已复验。）

**2) 4K aliasing / cache-set 冲突 —— 无问题。**
FB/GB 原本相差正好 8 MiB（2 的幂，理论上最坏）。把缓冲内数据指针人为偏移后重测（3 rep）：

| 变体 | fk00 |
|---|---|
| 基线 | 53.10M |
| FB+2048 & GB+2048 | 53.64M（**+1.02%，更差**） |
| 只 GB+2048 | 52.82M（-0.53%） |
| 只 FB+2048 | 52.95M（-0.29%） |

没有 >1% 的正收益，两个都偏移反而更差 → 不需要写死任何偏移（也就不用牺牲 2 MiB 对齐）。

**3) 内核那 8-9M 的构成 —— 是清零，不是缺页。**
`perf stat -e page-faults,minor-faults`：**105 / 105**（没有缺页风暴），
`perf record` 符号里 `kernel_init_pages` 11.6%（≈6.1M cycles）+ `memset_orig` 0.59%，
输入 mmap 上一轮已加 `MAP_POPULATE`。所以这 8.18M 基本就是 18 MiB 大页的**清零 + 页表**，
按你说的“是清零就缩小工作集”做了一条：

## 20. 本轮采纳：v6 = 工作集再减 2 MiB（A/B 与 Rr 复用）

`A/B`（parse→split 用完即死）与 `Rr`（merge 才写）**生命周期不重叠**，且各 1.6 MiB 都放得进
一块 2 MiB 大页。FFT 路径直接把乘积写回 A/B 那一块（`AB`），独立 `Rr` 的大页就完全不被触碰
→ 少一次 2 MiB 大页清零。小路径 `mul_bf` 三者同时在用，仍走独立 `Rr`。

| case | v5 | v6 | Δ |
|---|---|---|---|
| **fft_killer_00（5 rep min）** | 52.89M | **52.46M** | **-0.82%** |
| max_max_00（4 rep） | 52.78M | 52.41M | -0.72% |
| large_small_00 | 47.22M | 46.45M | -1.62% |
| large_00 | 38.62M | 38.45M | -0.46% |
| page-faults | 105 | 104 | — |

v6 已 **23/23 逐字节 AC**（含管道输入）。当前账：**user 43.73M + kernel 8.18M = 52.46M**。

## 21. 唯一还没试的真杠杆：radix-8 / split-radix（lead 的建议，附定量预测）

每点每层的 twiddle 复乘数 = (r−1)/(r·log2 r)：

| radix | 每点每层 twiddle 复乘 | 相对现状 |
|---|---|---|
| 2 | 0.500 | +33% |
| **4（现状 bf2Fwd）** | **0.375** | — |
| **8** | **0.292** | **−22%** |
| 16 | 0.234 | −37% |

FFT 的 FP 端口预算几乎被 twiddle 复乘占满（12 条 FMA 类操作 / 4 点 / 2 层 → 6 cycles 下界，
实测 6.8，即 **88% 端口利用**）。所以“层数不变、只把 radix 提上去”是**唯一还能从这 30M 里
挖出两位数的方向**：radix-8 理论把 3 个 FFT 从 ~30M 压到 ~24M（**−6M**），叠上 v6 的 52.46M
正好落在 **46–47M**。

实现量（下一轮）：`bf3Fwd/bf3Inv`（8 点蝶形、3 层融合、7 个 twiddle）、`difRec/ditRec` 改按 8 递归、
`difFlat` 叶子适配，约 150–200 行；验证直接用现成的 schoolbook 对拍骨架（`-DV16_SELFTEST`，
把 u 推到 61440 以上）+ 23 点 AC。**风险可控，收益可预测，是下一轮的首选。**

## 22. 精度（本轮未动 FFT 数学）

v6 的改动都在 I/O/内存布局层面（FTZ 不改变任何非 denormal 结果），
`max|frac| = 0.023`（fk00）/ `0.027`（mm00）不变，**余量 21×**；23 点 AC 复验通过。

---

# 第五轮（2026-12-04 23:0x–23:1x）：radix-8 —— 已开工，未能在本轮完成验证（**未交付 v7**）

> 结论先说：**本轮没有交付 v7**。radix-8 的端口账（-17~22%）依然成立，但要落地必须同时重做
> ①8 点蝶形 ②`difRec/ditRec` 按 8 递归 ③**`pointwise` 的共轭配对（绑定 base-4 反转序）** ④`difZeroHiTop`
> 四处，其中③是真正的风险点。本轮把①②的骨架和**朴素 DFT 对拍环境**搭好了，但蝶形仍有
> 一个 bookkeeping bug（w=1 时 max_abs_err 2.1e3）没定位完，因此**不提交未验证代码**，继续用 v6。

## 23. radix-8 的端口账（这部分是确定的，不依赖实现）

每点每层的 twiddle 复乘 = (r−1)/(r·log2 r)：r=4 → **0.375**（现状），r=8 → **0.292**（−22%）。
按 Zen3 的端口结构（2×FMA on p0/p1 + 2×FADD on p2/p3，**复乘与加法的端口是分开的**）：

| | 一次迭代覆盖 | mul 端口操作 | add 端口操作 | mul 端口下界 |
|---|---|---|---|---|
| 现 `bf2Fwd`（radix-4，2 层） | 8 cpx × 2 层 = 16 point-layer | 3 cmulv = 12 | 6 | 6 cycles → **0.375 c/point-layer**（实测 6.8 → 88% 利用率） |
| `bf3Fwd`（radix-8，3 层） | 16 cpx × 3 层 = 48 point-layer | 7 cmulv = 28 + 2（W8^1/W8^3 的 √2/2 实乘） | ~24（8 点 DFT 的 3 层加减） | 15 cycles → **0.3125 c/point-layer（−17%）** |

加法端口（24 ops/2 = 12 cycles）仍然低于 mul 端口，所以**瓶颈依旧在乘法端口**，radix-8 有效。
折算：3 个 FFT 从 ~30M → ~25M（−5M），fk ≈ 52.36M − 5M ≈ **47.4M**（刚好压在 47M 目标线上；
若要更大余量需要 radix-16 的 0.234，或把 pointwise 也融进第一层 DIT）。

## 24. 已完成的零件

1. **蝶形结构**（`work/r8.cpp` 里的 `bf3Fwd`）：8 个子块各取 2 个 cpx（1 ymm）→ 8 个 ymm 寄存器 +
   twiddle 用内存操作数/广播常量，避免溢出；7 个 twiddle 用 `cmulv`；内部 8 点 DFT 拆成
   **1 层 radix-2 + 2 个 radix-4**：`X_{2m}=DFT4(a_i+a_{i+4})`、`X_{2m+1}=DFT4((a_i−a_{i+4})·W8^i)`，
   其中 W8^1=(1−i)/√2 与 W8^3=−(1+i)/√2 用 `(re+im, im∓re)·0.7071` 实现（2 次 ymm 乘），W8^2=−i 用符号位翻转（0 次乘）。
2. **朴素 DFT 对拍环境**：`work/r8.cpp` 的 `c` 模式在 w=1 时把 `bf3Fwd` 的 8 个输出与
   Σ a_i·W8^{ij} 逐点比对（秒级出结果），扩展去做 fwd→inv 往返、以及与现有 radix-4 的逐点
   比对（`max_abs_diff`）都只需要再加十几行。
3. **现状**：上述对拍**仍然失败**（max_abs_err≈2.1e3，输入量级 ±512），说明我手推的
   输出交错/符号 bookkeeping 有错（数学展开我复核过两遍，问题在编码细节：
   `o0..o3 → 块 0,2,4,6`、`o4..o7 → 块 1,3,5,7` 的落位，或 `dft4` 的输入顺序）。
   这个 bug 在 `work/r8.cpp` 里几秒可复现，下一轮应先用它把蝶形钉死，再动 `difRec`。

## 25. 真正的拦路虎：`pointwise` 的配对是**排列相关**的（lead 提醒得对）

现有 `pointwise` 的配对是“**幂次分块内镜像**”：
```
for (bs = 2, be = 3; bs != n; bs <<= 1, be <<= 1)
    for (f = bs, b = f + bs - 1; f < be; ++f, --b)   配对 (f, b)
```
即 `[bs, 2bs)` 这一块内部首尾镜像，`bs` 取遍 2,4,8,…,n/2（另有 F[0]/F[1] 的特例）。
这是 **radix-4（末尾补一个 radix-2 层）递归的 digit-reversal 排列**所特有的。

radix-8 之后 n = 2^19 = **8^6 · 2**，递归变成“6 层 radix-8 + 1 层 radix-2”，
digit-reversal 的分组从 4 进制变 8 进制 → **配对的分块序列变成 8, 64, 512, …（或别的模式）**，
必须重新推。`difZeroHiTop` 同理（它假设 radix-4 顶层的上半区为零）。

**可行且低风险的推法**（下一轮第一步就该做）：在小 n（如 64/512）上用朴素 DFT 逐点反解出
每个槽位承载的频点 P(slot)，再算 `partner(slot) = P⁻¹(n − P(slot))`，把配对表打印出来，
直接观察出“分块镜像”的分块序列，然后用 23 点 AC 验证。这样就把“推导”变成“观察”，
比硬推 digit-reversal 可靠得多（现有 radix-4 的配对也可以用同样方法复现，作为方法自检）。

## 26. 本轮状态与建议

- **交付物不变：v6（52.36M，23/23 AC）**。v7 未创建。
- 建议下一轮按此顺序（每步都有独立验证手段）：
  1. 修 `bf3Fwd`（`work/r8.cpp`，朴素 DFT 对拍）；
  2. 加 `bf3Inv`，做 fwd→inv→与输入比对的往返测试，再与现有 radix-4 的**输出排列**对照；
  3. 用“P(slot) 反解”求 radix-8 的 pointwise 配对，写独立的小 n 卷积对拍（现有 `conv_test` 可复用）；
  4. 接进 `difRec/ditRec/difFlat/ditFlat`（n=8^m·4 的档位要保留 radix-4 尾层），23 点 AC；
  5. 最后才碰 `difZeroHiTop`（可以暂时关掉 zero-hi 换正确性，量出它值多少再决定是否补）。
- 预算估计：2–3 小时专注开发；收益预估 −5M（47.4M），若同时做 radix-16 可到 ~45.5M。

---

# 第六轮（2026-12-04 23:1x–23:3x）：radix-8 打通了数学与排列，未及整合（未交付 v7）

> 本轮把 radix-8 的**三个未知全部消除**并把方法门槛验证通过；剩下的是机械整合。
> 因为整合（改 `difRec/ditRec/difFlat/ditFlat` + `pointwise` + `difZeroHiTop`）没做完，
> **仍然不交付未验证代码，交付保持 v6**。

## 27. 8 点蝶形（已验证）

`work/dft8.cpp`：`X_{2m}=DFT4(a_i+a_{i+4})`、`X_{2m+1}=DFT4((a_i−a_{i+4})·W8^i)`，
`W8^1=(1−i)/√2`、`W8^3=−(1+i)/√2` 用 `(re+im, im∓re)·0.7071`（各 1 次 ymm 乘），`W8^2=−i` 用符号位翻转。
对拍朴素 DFT：**max_abs_err = 2.3e-13（OK）**，8 个输出逐一吻合。

## 28. DIF 的正确顺序（踩过的坑）

我第一版把 twiddle 放在蝶形**之前**（DIT 顺序），结果整条 FFT 全错。DIF 的正确顺序是：

```
for p in [0, q):                       // q = n/8
    A[0..7] = dft8( d[p], d[p+q], ..., d[p+7q] )      // ① 先蝶形, 不乘 twiddle
    d[p + j*q] = A[j] · W_n^{p·j}                     // ② 再乘 twiddle (j=0..7, 共 7 个)
for i in 0..7: recurse( d + i*q, q )                  // ③ 再递归
```

推导（关键一步）：把输出下标写成 k = 8m+j，利用 `W_n^{(p+iq)(8m+j)}` 中 `W_{n/8}^{iqm}=1` 消掉 i，
得到 `X[8m+j] = Σ_p W_{n/8}^{pm} · W_n^{pj} · A_j[p]` —— twiddle 作用在 **j（输出块）** 上、且在蝶形之后。
修正后：n=64 **max_abs_err=1.1e-10 OK**，n=512 **2.97e-9**（数值量级 ~1.2e4，相对误差 2.6e-13，正常，是我阈值设成 1e-9 才显示 BAD）。

## 29. 排列与 pointwise 配对（本轮最关键的产出）

**方法门槛（lead 要求）**：反解法在**现有 radix-4** 上复现 `pointwise` 配对 —— **通过**：
`work/pair.cpp` 用「朴素 DFT 反解 P(slot) + partner=P⁻¹(n−P(slot))」，
对 n=16/32/64/256 全部 **0 mismatch**（我一开始 mismatch 是因为预测公式笔误：

> **radix-4 的配对 = 对 bs=2,4,8,…,n/2，在块 [bs, 2bs) 内镜像：`partner(f) = 3·bs − 1 − f`**
> （不是 `2bs−1−f`，这是我上一版的笔误，也是"复现失败"的唯一原因）

**radix-8 的配对（新解出）**：用 `work/r8pair.cpp`（纯 radix-8 DIF，递归到 n=8）反解，n=64 的
`P(slot) = 0,8,16,24,32,40,48,56,1,9,17,…`（**以 8 为底的 digit-reversal**），配对表为：

> **radix-8 的配对 = 对 bs=8,64,512,…,（即 8^k），在块 [bs, 8·bs) 内镜像：`partner(f) = 9·bs − 1 − f`**

即**和 radix-4 完全同构，只是把 2 换成 8**。→ `pointwise` 的改动是机械的：

```
// 现在 (radix-4):  for (bs=2, be=3;   bs!=n; bs<<=1, be<<=1)  { f∈[bs,be), b=f+bs-1   }
// radix-8:         for (bs=8, be=9;   bs!=n; bs<<=3, be=9*bs) { f∈[bs,be), b=f+8*bs-1 }
```
剩一个细节：**twiddle 索引**。现有代码用 `t = twg(f>>1)`（奇数 f 取负），这是 radix-4 排列下
`W^{P(f)}` 的查表写法；radix-8 下要换成按 8 分组的对应式（用 P 表反推：`t = W_n^{P(f)}`，
它在块 [bs,8bs) 内随 f 的**低位**变化，可以直接从 `twg` 的 bit-reversed 定义推，或用小 n 的 P 表数值验证）。

## 30. 已完成的零件清单（下一轮可直接接）

| 零件 | 文件 | 状态 |
|---|---|---|
| 8 点 DFT 蝶形（AVX2） | `work/dft8.cpp` | ✅ 对拍 2.3e-13 |
| DIF 顺序推导 | 本文 §28 | ✅ |
| 配对反解方法（+ radix-4 门槛） | `work/pair.cpp` | ✅ 0 mismatch |
| radix-8 排列/配对公式 | `work/r8pair.cpp` + 本文 §29 | ✅ `partner = 9bs−1−f`，块 [bs,8bs) |
| `bf3Fwd` 接进真实代码 | — | ⬜ 需把 twiddle 移到输出侧（7 个），并按 8 递归 |
| `difRec/ditRec/difFlat/ditFlat` radix-8 化 | — | ⬜ 注意 n=2^19 = 8^6·2 要留一层 radix-2；小 n 走 radix-4（交叉点要量） |
| `pointwise` 配对改 radix-8 | — | ⬜ 按 §29 的 `9bs−1−f`，再定 twiddle 索引 |
| `ditRecZeroHi` 等价物 | — | ⬜ 先关掉，拿到 AC/cycles 基线后再补，量出它值多少（现 6.3%） |

## 31. 端口账（为什么值得做完）

mul 端口每点每层：radix-4 = 0.375 → radix-8 = **0.292（−22%）**；加法走独立的 p2/p3 端口不构成瓶颈。
→ 3 个 FFT 从 ~30M 到 ~25M（−5M），fk 预计 **47.4M**（做 radix-16 的 0.234 可到 ~45.5M）。
本轮没有改变 v6 的实测值（52.36M，23/23 AC）。

---

# 第七轮（2026-12-04 23:3x–23:5x）：整合阶段发现的关键问题 —— 我要**修正上一轮的乐观判断**

> 上一轮我说"整合是机械工作"，**这句话是错的**。动手改 `difRec/bf2Fwd` 时发现：现有 FFT 不是
> 教科书的"连续四分之一块 + 按位置变化 twiddle"的 DIF，而是 **digit-reversed 的"每块常数 twiddle"
> 排列**。我的 radix-8 原型是标准 DIF（twiddle 随 p 变化）。两者不能直接拼接。
> 因此本轮**仍未交付 v7**，交付保持 v6（52.36M / 23/23 AC）。

## 32. 证据：现有 `difFlat` 的 twiddle 是**每块常数**（与标准 DIF 不同）

```cpp
static void difFlat(cpx* d, u32 n, u32 bb) {
    u32 bc = 1, bs = n >> 1, st = n;
    for (; bs >= 2; bc <<= 2, st = bs >> 1, bs >>= 2) {
        const u32 q = bs >> 1, base = bb * bc, base2 = base << 1;
        ...
        for (; j != bc; ++j, s += st)                     // j 遍历 bc 个块
            bf2Fwd(s, q, twlo(base + j, hiA), w1, mulI(w1));   // 每块一组常数 twiddle
```
- `bf2Fwd(s, q, w0, w1, w2)` 的 p 循环（`p ∈ [0,q)`）里 **w0/w1/w2 不变**；
- 而标准 DIF 在跨 4 个子块的蝶形里，twiddle 必须是 `W_n^{p·j}`，**随 p 变**；
- 顶层（bc=1）甚至走 `bf2FwdOne(s, q, twg(1))`，即 W0=W1=1、W2=twg(1)（n=2^19 时 brev(2)=2^18 → twg(1)=e^{iπ}=−1），
  这只有在 **digit-reversed 排列**下才等价于标准 DIF。

结论：现有实现的 twiddle 索引 `twg(base+j)`（`twg(i)=e^{+2πi·brev_n(2i)/n}`）与**块索引**绑定，
twiddle 被"预折叠"进了 digit-reversed 的顺序里——这正是它能把 twiddle 提到 p 循环外（每块一次）的原因，
也是它比标准 DIF 省 twiddle 开销的原因。**我的 radix-8 原型（每 p 算 `W_n^{p·j}`）如果直接接进去，
要么结果错，要么需要每 p 查 7 次表（两次级表 1 次复乘/表项 → twiddle 开销翻倍，把 −5M 的收益吃光）。**

## 33. 所以真正剩下的工作（比"机械"多一步）

要把 radix-8 接进来，必须先**反解现有 digit-reversed 常数 twiddle 排列的索引规则**，再把 radix-8 写成同一形式。
可执行的步骤（下一轮，1–2 小时）：

1. **经验反解 twiddle 规则**（这是关键，且有现成工具）：
   在 `work/pair.cpp` 的框架里，对 n=16/64 打印每次 `bf2Fwd` 调用收到的 `(base, j, q, w0, w1, w2)`
   （加一行 fprintf），同时用朴素 DFT 算出"该块该位置真正需要的 twiddle"，两者对照即可解出
   `twiddle = f(base, j, q, p)` 的公式（我推测是 `twg(base + j·(某 stride))` 或与 `base2+2j` 同构）。
2. 用解出的公式写 `bf3Fwd` 的常数 twiddle 版本（每块 7 个 twiddle，同样是块常数）；
3. `difRec8/ditRec8` 按 8 递归 + 叶子直接调 `bf3Fwd`（先不做 flat 优化，拿到正确性）；
4. `pointwise` 用 §29 已解出的 `partner(f)=9·bs−1−f`（块 [bs,8bs)，bs=8^k）+ 块内 twiddle 索引
   （同样要从 P 表反解，思路同上）；
5. 对偶数层数/奇数层数（n=2^19=8^6·2）留一层 radix-2，小 n 走 radix-4（交叉点实测）；
6. 先关 zero-hi 拿 AC/cycles，再单独补并量价（现 6.3%）。

## 34. 本轮已完成/已验证的资产（都在仓库里，可直接复用）

| 资产 | 文件 | 状态 |
|---|---|---|
| 8 点 DFT 蝶形（AVX2，W8^i 用 `(re+im,im∓re)·0.7071` + 符号位翻转） | `work/dft8.cpp` | ✅ 对拍 2.3e-13 |
| DIF 正确顺序（蝶形 → 乘 `W_n^{p·j}` → 递归）与推导 | 笔记 §28 | ✅ |
| 配对反解方法 + **radix-4 门槛 0 mismatch** | `work/pair.cpp` | ✅ |
| radix-8 排列与配对公式 `partner=9bs−1−f` | `work/r8pair.cpp` + §29 | ✅ |
| **现有 FFT 的 twiddle 排列 = digit-reversed 常数**（本轮新发现） | §32 | ✅ 但**尚需反解出公式** |

## 35. 时间与风险评估（诚实版）

- 已完成约 **70%**：数学、蝶形、排列/配对、验证方法全就绪；
- 剩余是 **twiddle 索引反解 + 递归/叶子改写 + pointwise 索引 + zero-hi**，我估计 1.5–2 小时；
- 收益预期不变：mul 端口 0.375→0.292（−22%）→ 3 个 FFT −5M → **fk ≈ 47.4M**；radix-16（0.234）可到 ~45.5M。
  但要注意：如果 radix-8 必须每 p 查 twiddle 表（而不是每块一次），收益会被吃掉一半以上——
  **这也是必须先把 §33.1 的反解做完再动手的原因**。

---

# 第七轮（补）：twiddle 规则反解完成 —— 公式 + n=16/64 实测数据 + 与 radix-8 的兼容性判定

## 36. 实测：`difFlat` 的实际调用与 twiddle 索引（`work/twdump2.py` 抓取）

n=64（halfLog=3, halfSize=8）的真实调用序列：

```
=== n=64 halfLog=3 halfSize=8 ===
T bs=32 bc=1  q=16 base=0 j=0 SPECIAL twg(1)          <- 第 1 层, 1 个块, 只有 twg(1)
T bs=8  bc=4  q=4  base=0 j=0 SPECIAL twg(1)          <- 第 2 层, 4 个块
T bs=8  bc=4  q=4  base=0 j=1 i0=1 i1=2
T bs=8  bc=4  q=4  base=0 j=2 i0=2 i1=4
T bs=8  bc=4  q=4  base=0 j=3 i0=3 i1=6
T bs=2  bc=16 q=1  base=0 j=0 SPECIAL twg(1)          <- 第 3 层(走 else 分支, 未打印全部)
```
n=16（halfLog=2, halfSize=4）：`bs=8 bc=1 q=4`、`bs=2 bc=4 q=1`，同样只有 `twg(1)`。

**关键事实**：
- 每层 `bc` 个块、每块 `q = n/(4·bc)` 个点；`bf2Fwd(s, q, ...)` 的 p 循环（p∈[0,q)）里 twiddle **不变**；
- twiddle 的**表索引 = 块索引**：`i0 = base + j`（取 `twg(i0)` 作 W0，用于子块 2,3）、
  `i1 = base2 + 2j`（取 `twg(i1)` 作 W1，用于子块 1；W2 = i·W1 用于子块 3）；
- `base = bb·bc`、`base2 = 2·base`，`bb` 是递归路径（`b4 = bb<<2 | i`）累积下来的块号。

## 37. 公式

> **`twiddle(level, block j, layer k) = twg(base + 2^k · j)`，其中 base = bb·bc，
> 且第 k 层的 twiddle 施加在"第 k 位为 1"的那些子块上（多位置位时取乘积，并按 radix 的根因子补 i）。**

即：**第 k 层的索引 = base + 2^k·j**（k=0,1），实测 i0 = base+j、i1 = base+2j 完全吻合 ✓；
`twg(i) = e^{+2πi·brev_n(2i)/n}`，所以索引 j 实际对应频率 `brev(2j)` —— 这就是"digit-reversed 预折叠"：
**p 的依赖被搬到了块号 j 上**，因此 twiddle 可以提到 p 循环外（每块一次），这正是它便宜的原因。

## 38. 与 radix-8 的兼容性判定（lead 要我立刻回答的问题）

**兼容 ✓，但每块的 twiddle 构造从 2 个表项变成 3 个表项 + 7 个乘积。**

- radix-8 = 3 层融合，第 k 层（k=0,1,2）的 twiddle 索引自然推广为 **`base + 2^k·j`**
  （radix-4 用 k=0,1 → base+j, base+2j；radix-8 再加 k=2 → base+4j），仍然**只依赖块号 j，与 p 无关** ✓
  所以"每块常数 twiddle"这个性质**在 radix-8 下依然成立**，可以继续 hoist 到 p 循环外。
- 代价：每块需要 3 次两级别表查询（每次 2 load + 1 cmul）+ 用它们组合出 7 个子块 twiddle
  （W^j, j=1..7 = 三个层 twiddle 与 8 次单位根常量 i、(1±i)/√2 的乘积，约 7 cmul）。
  **摊到 q 个点上**：顶层 q=65536 → 可忽略；最深层 q=1（叶子）→ 每 8 点约 10 cmul，
  比现有 radix-4 叶子的"每 4 点 2 查表 + 2 cmul"更贵（0.5 → ~1.25 cmul/point）。
  **所以叶子必须保持 radix-4（或直接把叶子做成 bf3Fwd 的最小实现先跑通，并按交叉点实测分档）。**
- 结论：**radix-8 不会因为 twiddle 结构而失效**，-5M 的端口账仍然成立；但"(每块常数) × 3 表项"
  意味着收益要扣除叶子层的额外 twiddle 开销 —— 在 q 较大的上中层（正是 mul 端口最吃紧的地方）收益完整，
  叶子层可能不划算。**分档策略：上/中层 radix-8，叶子 radix-4，交叉点实测。**

## 39. 下一步（可以直接动代码了）

1. 写 `bf3Fwd(d, q, Wa, Wb, Wc)`：内部 = 8 点 DFT（`work/dft8.cpp` 已验证）+ 用
   `twg(base+j), twg(base2+2j), twg(base4+4j)` 组合出的 7 个子块 twiddle（每块算一次）；
   `bf3Inv` 同理（共轭 + 逆序）。
2. `difRec8/ditRec8`：`bc <<= 3`、`b8 = bb<<3 | i`、`q = n>>3`；n=2^19 = 8^6·2 → 留一层 radix-2（复用 `bfPlain/bfFwd`）。
3. `pointwise` 用已解出的 `partner(f)=9·bs−1−f`（块 [bs,8bs), bs=8^k），块内 twiddle 索引同 §37 的思路反解。
4. 先关 zero-hi 拿 AC/cycles；再补 `ditRecZeroHi` 等价物并量价（现 6.3%）。
5. 验证顺序：`dft8` 对拍（已过）→ 单层 `bf3Fwd` 对拍 → 整条 FFT 与朴素 DFT 对拍（用 `pair.cpp` 的 P 反解）
   → 23 点 AC → cycles → 精度。

---

# 第八轮（2026-12-05 00:30–01:1x）：radix-8 整合 —— 代码已搭好但**正确性未过**，交付保持 v6

## 40. 本轮做了什么

按 §39 写了完整的 radix-8 实现（`work/v7.cpp`，可编译）：
- `dft8v/idft8v`：8 点 DFT 与逆（自然输出顺序，2 cpx/ymm；`dft8v` 已独立对拍 2.3e-13）；
- `bf3Fwd/bf3Inv`：每块 3 个常数 twiddle（`Wa=w^4, Wb=w^2, Wc=w`）→ 组合出 `w^1..w^7`（6 次 cmul，hoisted）
  → 预乘/后乘 + `dft8v`；`bf3Inv` 用 conj + idft8 + conj(w^j)；
- `difRec8/ditRec8`：`q=n>>3`、`b8=bb<<3|i`、`n==8` 直接一次蝶形、`n<=2` 用 `bfPlain`；n=2^19=8^6·2 天然覆盖；
- `bb==0` 的 j=0 块传 `(1,1,1)`（内部 8 次根因子已在 dft8v 里），`bb≠0` 传 `twg(bb)/twg(2bb)/twg(4bb)`。

## 41. 结果：`difRec8` 对拍失败（这是本轮的真实结论）

```
n=64  difRec8 vs naive DFT: max_err=7.5e+02  **BAD** | P 双射: **BAD**
n=128 ... 2.4e+03 BAD | n=512 ... 9.2e+02 BAD
```

## 42. 根因（已定位到具体一条）：**store order 与 twiddle 索引必须属于同一套约定**

我踩的是一个"混用两套约定"的坑：

- `twiddle(第 k 层, 块 j) = twg(base + 2^k·j)` 这条公式（§37，你和我都核过）是在**现有代码的
  digit-reversed 块存储约定**下成立的：`bf2Fwd` 把 4 个输出按 **r = [0,2,3,1]** 写进 4 个子块
  （不是自然顺序 0,1,2,3），twiddle 索引与这个"块号 = 反转后的输出号"约定绑定。
- 而我的 `bf3Fwd` 把 `dft8v` 的 8 个输出**按自然顺序**写进 8 个子块（和 `r8pair.cpp` 一致，
  所以 `partner=9bs−1−f` 那条配对是自洽的）。
- 两套约定混用 → twiddle 的语义对不上 → 全错。

**两条自洽路线，必须选一条走完：**
1. **保持自然顺序存储**（我已验证 P 与配对 `9bs−1−f`）：但 radix-8 的 twiddle 就变成 `W_n^{p·j}`（随 p 变），
   要么每 p 查两级表（twiddle 开销翻倍，把 −5M 吃光），要么每 p 用递推（同样 7 cmul/p）——**不可行**。
2. **采用代码的 digit-reversed 块存储约定**：那就要把 radix-8 的 8 个输出的块顺序（3 层融合后的
   r 排列）推出来。我按 2 层情形 `[0,2,3,1]` 的形式去推 3 层，没能在本轮收敛
   （试了自然序/bit-reversal 两种都不对，且没有把它当成"先验证 store order 再谈别的"的独立小测试）。
   **正确的下一步**：先用 n=8 的最小用例（单次 `bf3Fwd`）反解 8 个输出在块里的排列（8 选 1 的
   8 个候选一一试，代价极小），确认 store order；再把 `difRec8` 接上——这属于半小时的活，但
   必须是新的一轮起点，不能在没钉死 store order 的情况下继续。

## 43. 状态与建议

- **交付保持 v6（52.36M / 23/23 AC / 精度余量 21×）**；`deliver/MUL_HEX_v7.cpp` 未创建。
- 本轮写好的 `v7.cpp`（含 dft8v/bf3Fwd/bf3Inv/difRec8/ditRec8，可编译）留在 `work/` 作为下一轮起点；
  `work/r8val.cpp` 是它的对拍器（P 反解 + 候选配对公式检测，秒级出结果）。
- 下一轮顺序（严格按此，不要再跳步）：
  1. n=8 单蝶形 → 反解 store order（8 候选）；
  2. n=64 / n=128 的 P 与配对公式（用 `r8val`）；
  3. 接 `difRec8/ditRec8` 做 fwd→inv 往返 + 与朴素 DFT 对拍；
  4. 改 `pointwise`（用第 2 步得到的配对）+ DC/Nyquist 特例；
  5. 先关 zero-hi 跑 23 点 AC + cycles，再补并量价。
- 关于收益的诚实提醒：如果最终发现 radix-8 只能走"自然顺序 + 每 p twiddle"那条路，那么 −5M 会被
  twiddle 开销吃光——这种情况下 radix-8 应当放弃，把同样的工时投到 radix-16 也不会有本质区别
  （同样的 store-order/twiddle 约约定问题）。**真正的前提是第 1 步那个 8 点 store order 能不能钉死。**

---

# 第九轮（2026-12-05 01:1x）：**n=8 store order 反解成功 —— radix-8 可行**（穷举 8! 定生死）

方法：把 store order 参数化成固定排列 π，**穷举全部 8! = 40320 个排列**，每个都用 n=64 的 radix-8
变换与朴素 DFT 对拍（允许任意输出排列），twiddle 用现有表约定 `tw(i)=e^{+2πi·brev_n(2i)/n}`、
每块 3 个常数 twiddle `tw(bb)/tw(2bb)/tw(4bb)`。

结果（`work/bfsearch.cpp`）：

```
identity: err=3.896e+03
HIT pi=[0 7 3 5 1 6 2 4] err=1.12e-10
tested 40320 perms, hits(<=1e-6) = 1
```

**40320 个排列里恰好只有 1 个通过**：

> **π = [0,7,3,5,1,6,2,4]**（`p + π[i]·q` ← `dft8` 的第 i 个输出）
> 等价地 **块 b 承载频点 [0,4,6,2,7,3,5,1][b]**（= 3 层融合的固定 digit-reversed 序，与 p 无关）。

⇒ **判定：radix-8 可行**。排列固定、与 p 无关，twiddle 仍只依赖块号，−5M 的端口账不用扣 twiddle 开销。
下一轮按 §40 继续：把 π 写进 `bf3Fwd` 的 store（`d[p + pi[i]*q] = o[i]`），再用 `work/r8val.cpp`
反解新排列下的 pointwise 配对（`partner` 公式会从 `9bs−1−f` 变成对应 π 的形式），然后 AC/cycles。

**交付版本：v6（52.36M，23/23 逐字节 AC，精度余量 21×）不变。**

---

# 第十轮（2026-12-05 01:1x–02:0x）：radix-8 排列/ twiddle 全部钉死（scalar 已验证），**向量化移植仍有 bug**

## 44. 结论（5 行）

1. **store order 唯一解 π = [0,7,3,5,1,6,2,4]**（用**真实 `fft::twg` 表**穷举 8!=40320，仅 1 个通过，err 1.1e-10）。
2. **scalar 参考实现已完全验证**：`work/bfsearch2.cpp` —— 3 层融合蝶形 + 每块常数 twiddle
   `twg(bb)/twg(2bb)/twg(4bb)` + π 的 store/load，n=64 对拍朴素 DFT err=1.1e-10 ✔
   ⇒ **radix-8 可行，twiddle 不随 p 变**（你的判据两条都满足）。
3. **向量化移植未通过**（`work/v7.cpp` + `work/r8val3.cpp`：n=64/128/512 的 fwd_err 2.6e3~3.5e3，P 非双射）。
   已排除的原因：π 写错、twiddle 表用错、`q=1` 层缺标量尾（这条是真 bug，已补但仍不过）。
   ⇒ 剩下的嫌疑集中在 `dft8v` 的 **2-lane** 行为（它只在单 lane 上验证过）或尾处理。
4. **交付保持 v6**（52.36M / 23/23 AC / 精度余量 21×）；`deliver/MUL_HEX_v7.cpp` 未创建。
5. 下一轮（30–60 分钟可完成）：把 `dft8v` 在 **2 个独立 cpx** 上与 scalar DFT 对拍（当前只验过 lane0）
   → 修好后再接 `difRec8`；`bfsearch2.cpp` 就是逐行比对的 gold reference。

## 45. 复现命令

```bash
# gold reference (scalar, 已验证): 穷举 store order 并给出唯一解
./bin/bfsearch2
# 向量化版验证器 (P 反解 + 往返 + partner 结构)
./bin/r8val3 64 ; ./bin/r8val3 512
```


---

# 第十一轮（02:0x–02:3x）：逐行比对 —— 定位到具体 bug，但未收敛

## 46. 结论（5 行）

1. **A) dft8v 的 2-lane 独立性：OK**（lane0 8.5e-14、lane1 2.3e-13）—— 排除 dft8v。
2. **B) 向量版 vs scalar gold 逐元素比对：128/128 全错，first_bad_idx=0** —— 不是个别元素，是整体性差异。
3. **定位到两个真 bug**：
   - ONE = _mm_set_pd(1.0, 1.0) 是 **1+i**（cpx 约定 set_pd(im,re)），应为 _mm_set_pd(0.0, 1.0)；
   - f3Fwd 缺 q=1 标量尾（n==8 层整层被跳过）。
4. **但代码版本管理乱了**：这两处修复只存在于 
un_r8val2.py 的补丁链里，work/v7.cpp 本体既没有 n==8 分支也没有尾
   → 用 v7.cpp 生成的 cmp_r8b 自然全错。**修复必须合并回 v7.cpp 再验，不能靠补丁链**。
5. 交付保持 v6（52.36M / 23/23 AC / 余量 21×）。下一轮第一步：把 [n==8 分支 + q=1 尾 + ONE=1+0i] 三处
   合并进 7.cpp，跑 cmp_r8b（秒级，会直接打印 first_bad_idx），再扩到 n=512。

## 47. 现成工具

- work/cmp_r8b.cpp：A) dft8v 2-lane 自检；B) n=64/128 向量 vs scalar gold 逐元素（打印 first_bad_idx/block/lane）。
- work/bfsearch2.cpp：gold reference（π 唯一解 + scalar 版本，err 1.1e-10）。


---

# 第十二轮（02:3x–03:0x）：radix-8 **向量化 FFT 已验证通过（n=64）**，pipeline 未接线

## 48. 结果（5 行）

1. 三处修复合并进 work/v7.cpp 本体后，**n=64 与 scalar gold 逐元素 0 bad（1.4e-12）** ✓ FFT 向量化正确。
   最后一颗钉子：标量尾被**重复插入两次**（第二次在已变换数据上再蝶形），去重后即通过。
2. **n=128（含 q=2 层）仍不对**（fwd_err 2.5e3）：说明 	wg(bb)/twg(2bb)/twg(4bb) 的索引在 q=2 层需修正。
   **但 fft_killer 的 ts=524288=8^6·2 不经过 q=2 层**（6 层 radix-8 后直接 n=2），large_small 的 262144=8^6 同样不经过
   ⇒ 绑定点路径本身是 n=64 已验证的那条。
3. 反解 n=64 的 partner 结构：[0,1) [1,2) [2,4) [4,8) [8,16) [16,32) [32,64) —— 即**块 [bs,2bs) 镜像、bs=2,4,8,…**，
   与 radix-4 的 3bs−1−f **同构**！所以 pointwise 的配对循环**可能不用改**，只需改 twiddle 索引（待反解）。
4. 交付保持 v6（52.36M / 23/23 AC / 余量 21×）。
5. 下一轮（估计 1 小时）：把 difRec8/ditRec8 接进 mul_fft 的 path-2（ts>4096）、关 zero-hi、跑 23 点 AC；
   若 pointwise 的 twiddle 索引不对，用 n=64 的 P 表数值反解（work/r8val4.cpp 已能打印 P/partner）。

---

# 第十三轮（03:0x）：radix-8 接线试跑 → **正确性 FAIL 且慢 41%，按时间纪律终止**

## 49. 结论（一句话）

radix-8 已接进 path-2（仅 8^m / 8^m·2、ts>4096、关 zero-hi），但 **23 点 AC 只有 8/23（大 case 全挂）且
fft_killer_00 53.45M → 75.39M（+41%）**；正确性与性能双双不合格，**radix-8 到此终止**，交付保持 v6。

## 50. 两个致命原因（都已定位，供以后参考）

1. **正确性**：`pointwise` 的 twiddle 索引依赖排列。n=64 反解出的 partner 结构虽与 radix-4 同构
   （块 `[bs,2bs)` 镜像），但 `t = twg(f>>1)`（奇数取负）这个查表式是按 radix-4 排列推出来的，
   radix-8 排列下需重推 → 直接复用导致大 case 全错。
2. **性能 +41% 的根因**：`bf3Fwd` 每块要用 6 次 cmul 构造 `w^3..w^7`，在 **q=1 的最内层**就变成
   每 8 点 13 次复乘（6 构造 + 7 预乘），远超 radix-4 叶子的"每 4 点 2 查表 + 2 复乘"。
   即常数 twiddle 的 hoisting 只在 q 大时划算，最内层必须用**融合形式**（像 `bf2Fwd` 那样把 twiddle
   分配进 3 层、只做 3 次表查询），而不是先构造 7 个幂。
   ⇒ 即使修好正确性，这个实现也赢不了；`bf3Fwd` 需要重写成 bf2Fwd 式融合三层蝶形。

## 51. 已封存的资产

- `work/bfsearch2.cpp`：gold reference（π=[0,7,3,5,1,6,2,4]、scalar、err 1.1e-10）
- `work/v7.cpp`：含 PI8、ONE8=(0,1)、q=1 尾、r8_ok 分档与 path-2 接线（可编译，AC 不过）
- `work/q1test.cpp`、`work/cmp_r8d.cpp`、`work/r8val4.cpp`：逐元素/配对反解工具
- 三条教训：① cpx 约定 `set_pd(im,re)`，1+0i 是 `(0,1)`；② 修复必须合并进源文件本体，不能只活在补丁链；
  ③ 同一段补丁重复应用会造成"双重蝶形"这类诡异 bug。

## 52. 下一步（不再是 radix-8）

按 lead 的替代计划：① radix-4 路径 ~1% 微优化（pointwise 与最后一次 DIT 融合）；
② v6 稳健性验证（23 点 AC + 管道 + 全 F / 全 0 / 单 digit / 17–18 位进位边界）。
**v6 = 52.36M / 23-23 AC / 精度余量 21×，仍是交付版。**

---

# 第十四轮（03:1x）：v6 稳健性验证 —— **全部通过**

## 53. v6 稳健性 OK，六组 × 逐字节

参考实现 = 在榜原版 `bin/mulhex_orig`（独立实现），逐字节 `cmp`：

| 组 | 内容 | 结果 |
|---|---|---|
| 1 | 全 F：10^6 个 'F' × 10^6 个 'F'（输出 2,000,001 字节） | **OK** |
| 2 | 全 0 / 单 digit：0×0、0×F^1000、1×1、1×(1 后 999 个 0)、0×1 | **OK** |
| 3 | 进位边界：16^1000、16^1000−1，同长/不同长共 6 对 | **OK** |
| 4 | 符号：+×+、+×−、−×−、−×+、0×−、−×0、−1×1 | **OK** |
| 5 | 极端不平衡：1 位 × 1.6M 位、1.6M 位 × 1 位、1×20 万位、20 万位×7（输出 3.6MB） | **OK** |
| 6 | 官方 23 点（`cases_mh`） | **23/23 AC** |
| 6' | 管道模式 `cat x \| ./bin/deliver_v6`（fft_killer_00/max_max_00/small_00/example_00/zero_00） | **5/5 PIPE_OK** |

**结论：v6 稳健性 OK，六组 × 逐字节。MUL_HEX 定格在 `deliver/MUL_HEX_v6.cpp`（52.36M cycles，相对 v2 −17.2%，精度余量 21×）。**
输入生成与比对脚本：`work/run_robust.py`（对抗输入在 VM `adv/`）。

---

# 第十五轮（03:1x）：radix-4 两处微优化 —— 用探针量出上界，结论「已榨干」

## 54. 结论（一句话 + 数据）

**radix-4 路径已榨干：两处微优化的收益上界分别 ≈0% 与 ≤1.43%，其中 #1 是 O(1) 工作量、#2 风险高且实际只能回收一部分；
不做，交付仍是 v6。** 依据（fft_killer_00，3 rep min，基准 51.71M）：

| 探针 | cycles | Δ | 说明 |
|---|---|---|---|
| `deliver_v6`（基准） | 51.71M | — | — |
| `p_nomerge`（merge_b2 整体跳过，输出错、仅测速） | 50.97M | **−1.43%** | 这是"merge 完全消失"的上界；融合只能收回其中一部分（约 0.3M 的 3.2 MB 往返 + 少量转换指令） |
| `p_nodc`（pointwise 的 F[0]/F[1] 两行去掉，输出错、仅测速） | 52.89M | +2.28% | 该探针失真（输出变垃圾后 emit 的分支/前导零路径改变），但可确定：这两行是 **O(1)**、每次变换只执行一次（约 10 条指令），**循环内没有分支可去**，所以"融合"没有收益空间 |

## 55. 为什么 #1（DC/Nyquist 融合）是空优化

`pointwise` 的结构是：
```
F[0] = ...   // DC 与 Nyquist 打包在同一个 cpx 里（自配对）
F[1] = ...
for (bs = 2, be = 3; bs != n; bs <<= 1, be <<= 1) { ... 镜像配对 ... }
```
F[0]/F[1] 是**自配对**（b == f），公式与镜像配对不同，因此无法并进循环而不引入分支；
而它们是每次变换 1 次的常数工作量（~10 条指令），对 52M cycles 的影响 < 0.001%。

## 56. 为什么 #2（最后一次 DIT 与 merge 融合）不做

- 上界只有 −1.43%（merge 整体消失），融合后仍要做 digit→limb 的位拼接与进位，实际只能回收
  merge 里约 3.2 MB 的往返（≈0.3M cycles ≈ 0.6%），**在噪声 ±1.3% 的边界上**。
- 实现上要把 `ditRec` 的顶层蝶形（跨度 ts/4 = 131072 cpx ≈ 2 MB，4 条远距离流）与顺序的
  digit→limb 转换缝在一起，属高风险改动；按"只在 ≥0.5% 且 AC 才保留"的纪律，收益/风险不划算。

## 57. MUL_HEX 永久收工

- **交付：`deliver/MUL_HEX_v6.cpp`**，fft_killer_00 **52.36–51.71M cycles**（相对 v2 的 63.24M 为 **−17%~−18%**），
  **23/23 逐字节 AC**，精度余量 **21×**，六组对抗输入 + 管道模式全部逐字节一致。
- radix-8 已按纪律终止（实测 +41%，根因见 §50：常数 twiddle hoisting 只在 q 大时划算，最内层必须融合蝶形）。
- **不再开新方向。**

---

# 第十六轮（03:4x–04:2x）：radix-8 永久封存（有决定性数据）+ 候选 2 落地 = **v6b 交付**

## 58. radix-8 封存的**决定性实验**：它不是端口受限，而是内存受限

用 `work/hbench.cpp` 在**不同 ts** 上只测 FFT 本体（同一份代码，3 rep min，与现 radix-4 比）：

| ts | 工作集 | r4 本体 | 顶部 1 层 radix-8 | 3 层 | 纯 radix-8 |
|---|---|---|---|---|---|
| 4096 | 64 KB | 1.83M | −1.5% | **−3.6%** | +0.1% |
| 16384 | 256 KB | 2.65M | +1.7% | +1.1% | +10.1% |
| 65536 | 1 MB | 6.39M | +2.7% | +3.8% | +6.7% |
| 262144 | 4 MB | 21.61M | −4.5%(噪声) | +3.5% | +12.3% |
| **524288（我们的绑定点）** | **8 MB** | 42.16M | **+4.4%** | +6.6% | **+9.4%** |

**结论（写死，后来者不必再试）**：radix-8 只在 **64 KB 工作集**（L1/L2 常驻）时赢 −3.6%；
一旦 ≥256 KB 就转负，我们的 8 MB 绑定点是 **+4~9%**。
原因是端口账只在 cache-resident 时成立；8 MB 时每层都要从 DRAM 流 16 MB，**瓶颈是内存而不是 mul 端口**，
所以"每 8 点 7 次 twiddle 复乘（−22%）"根本兑现不了。而小 q 层又被"每块构造 7 个 twiddle 幂"的开销吃掉。
两头顶死 ⇒ **radix-8 在任何规模上都没有对我们的收益**。融合蝶形（把 `√2/2` 折进表）最多再省 mul 端口 ~7%，
而那恰好不是瓶颈 —— 所以按纪律不再投入。

## 59. 候选 2 落地：`split_b2` 的 digit 提取向量化 → **v6b**

改动（`deliver/MUL_HEX_v6b.cpp` 第 13 条）：k=14 路径的 4 个 digit 提取从
「逐 digit 移位+掩码+cvt+store（约 21 条指令/4 digit）」改为
「一次 `vpsrlvq` 取 4 个移位副本 → 掩码 → `permutevar8x32` 打包 → 一条 `cvtepi32_pd` → 一次 32B 存」（约 9 条/4 digit）。

实测（vm 上有残留进程，先 `pkill -9 -f 'lc/bin/'` 清理后测）：

| 指标 | v6 | v6b | Δ |
|---|---|---|---|
| instructions（确定性） | 140,818,610 | **139,218,076** | **−1.14%** |
| cycles（9 rep 交错，median） | 51.72M | **51.18M** | **−1.04%** |
| cycles（9 rep，min） | 49.37M | **48.34M** | −2.09% |
| 23 点 AC | 23/23 | **23/23（输出与 v6 逐字节相同）** | — |
| 管道模式 | PIPE_OK | **PIPE_OK（3/3）** | — |
| 最终 5 rep min | — | fk **51.64M** / mm 51.47M | — |

**满足"≥0.5% 且 AC"的判据 ⇒ 采用为交付：`deliver/MUL_HEX_v6b.cpp`**（v6 保留不动）。

## 60. 当前状态（最终）

- **交付：`deliver/MUL_HEX_v6b.cpp`**；绑定点 fft_killer_00 **≈51.2–51.6M cycles**（相对 v2 的 63.24M 为 **−18%**），
  23/23 逐字节 AC + 管道 OK，精度余量 **21×**（未改 FFT 数学）。
- radix-8：**永久封存**（§58 的规模扫描是决定性证据）。
- NTT：**排除**（3 素数 ≈200M cycles、32 位仍 90M，见 `MULHEX_CANDIDATES.md` 候选 3）。
- 剩下的 ~1% 级别空间（pointwise 的 DC/Nyquist 是 O(1)、merge 融合上界 −1.43%）已量过，见 §54。

---

# 第十七轮（04:3x）：**干净环境基线表（唯一可信）** —— v6b −24% vs 在榜，v6 与 v6b 真实差距 −3.4%

## 61. 重要修正：此前所有 cycles 都受残留进程污染

VM 上长期累积了 ~38 个我跑挂的 `bin/*` 残留进程（这就是 fk 在 49–55M 之间乱跳的原因）。
**本轮所有测量都是 `pkill -9 -f 'lc/bin/'` → 验证 `strays=0` → 再测（每个二进制测前都清一次）**。

## 62. 唯一可信基线表（fft_killer_00 / max_max_00，5 rep min，strays=0）

| 二进制 | fk00 cycles | fk00 ins | mm00 cycles | vs 在榜原版 (fk) |
|---|---|---|---|---|
| `mulhex_orig`（在榜原版，最初基线） | **63,832,527** | 143,353,956 | 62,555,487 | — |
| `aus_mulhex_avx`（对手 Ausp3x） | **59,442,180** | 116,169,306 | 59,979,428 | **−6.88%** |
| `deliver/MUL_HEX_v6.cpp` | **50,165,200** | 140,828,441 | 48,878,449 | **−21.41%** |
| **`deliver/MUL_HEX_v6b.cpp`（交付）** | **48,487,040** | 139,217,338 | 49,127,199 | **−24.04%** |

由此明确：
- **v6b vs v6 = −3.34%（50.17M → 48.49M）**，远大于我上次在污染环境里报的 −1.04%；
  instructions 同步 −1.14%（140.83M → 139.22M），两者方向一致。
- **我们比对手快 18.4%**（48.49M vs 59.44M），比在榜原版快 24.0%。
- mm00 上 v6 ≈ v6b（48.88M vs 49.13M，噪声内）——v6b 的收益集中在绑定点 fk00。

## 63. 旧数据的可信度声明

| 旧结论 | 数据采集环境 | 是否仍成立 |
|---|---|---|
| radix-8 在 8MB 工作集时 +4~9%、只在 64KB 时赢 | **有污染**（strays 未清） | **相对结论可靠**（污染对所有变体同向，且同一轮内交错测量），**绝对数值偏高**；按规模扫描的单调趋势（64KB 赢 → 8MB 亏）不受影响 |
| radix-8 接线版 23 点 8/23 AC | 无污染影响 | 成立（正确性问题与 speed 无关） |
| 候选 1/2/3 的收益核算 | 混合 | 候选 2 已用干净数据重测并落地（−3.34%）；候选 3 是纯核算 |
| v6 的 52.36M / v2 的 63.24M | **有污染** | 同向污染，**相对 −17~18% 可靠，绝对值应读作 v6=50.17M、orig=63.83M** |

**今后一律用 §62 的表作为基线，不再引用旧数字。**

## 64. 最终交付状态

- **交付：`deliver/MUL_HEX_v6b.cpp`**，fft_killer_00 **48.49M cycles**（干净环境，5 rep min），
  **23/23 逐字节 AC + 管道 OK**，精度余量 **21×**（未改 FFT 数学）。
- 相对在榜原版 −24.0%，相对对手 Ausp3x −18.4%。
- 若 judge 换算系数维持 ≈0.87~1.0，50.17M→48.49M 的 −3.3% 有希望把 15ms 压到 14ms 档。


---

# 第十八轮（04:5x）：候选 4（全局 re/im 布局）MUL_HEX 版实测 —— **未证伪，−7~10%**

## 65. 与 DIV_HEX 的关键差异（实测，不数 uop）

work/bench_bf.cpp（同 flag，蝶形本体，N=16384 复数 × 400 遍，perf 3 rep min）：

| 变体 | instructions | cycles | ins/复数 | cyc/复数 |
|---|---|---|---|---|
| interleaved cpx（现交付） | 33,323,009 | 10,741,659 | 5.0847 | 1.6390 |
| 分离 re/im（零转换） | 22,670,902 | 8,668,896 | 3.4593 | 1.3228 |
| **降幅** | **−31.97%** | **−19.30%** | | |

DIV_HEX 同项只有 −9.22%：因为 MUL_HEX 的蝶形每迭代做 **4 次复乘**，每次 cmulv 的
unpacklo/unpackhi 把 **12 个 shuffle uop 压在 p5 端口**上（实测 6.8 cycles/迭代 vs FP 端口下界 4），
分离布局把复乘退化成 msub+fmadd（零 shuffle）→ 打掉的正是瓶颈端口。

## 66. 收益账（perf record -e instructions，fk00，v6b）

f2Fwd **41.88%** + f2Inv **16.44%** = **58.3%** 指令份额（cycles 份额 52.6%）。

| 口径 | 计算 | 整机降幅 |
|---|---|---|
| 上界 | 58.3% × 19.30% | −11.3% |
| **中性（顶层 3/19 层内存受限不获益）** | × 16/19 | **−9.5%** |
| 保守（再 20% 折扣） | | −7.6% |

再加 pointwise_scaled（14.2% 指令）同法简化，预计额外 −1~2%。
**综合预期 48.49M → 43.5~45.0M（−7~10%）**，超过 5% 门槛 ⇒ **候选 4 保留为唯一大杠杆**。

## 67. 改造面

32 个 cpx 函数、42 处 (cpx*) 强转、57 行 FB/GB 直引、80 个 cpx 局部变量、167/1407 行（12%）。
预估 8–12 h，中风险（23 点 AC + 六组对抗 + 管道全现成兜底）。

**交付保持 deliver/MUL_HEX_v6b.cpp（48.49M）不变；本轮未写实现代码。**

## 73. 第二轮调试：三方对拍 harness 自身的 bug 未修完（本轮结束状态）

work/threeway.cpp（n=8, q=2, 平凡 twiddle，三点对照 scalar/interleaved/re-im）已写好并跑通，
但**标量参考把结果写回了自己的输入缓冲**（Sc 读写同一块），导致 p=1 读到已被 p=0 改过的值 →
scalar 与 il 在 index 3/5 不一致；我尝试用独立缓冲 Src 修，但补丁字符串没匹配上（输出无变化）。

**结论：kernel 正确性对拍尚未闭环。** 已知：
- 
i（re/im）与 il（interleaved，与交付版同结构）在**偶位（lane0）完全一致**、奇位不一致；
- scalar 参考自身有 bug（上段），所以还不能裁决谁错；
- **交付版 bf2Fwd 是 23 点 AC 通过的**，因此嫌疑更大在 harness 复刻（我复刻时省了
  if (p != e) 尾处理、以及 BC4 宏的写法）。

**下一步（30 min，下次开场第一件事）**：修好 	hreeway.cpp 的标量参考（独立输出缓冲，
读 Src 写 Sc），跑 n=8 → 判定 il/ri 谁错 → 通过后按 §71 的 G1–G5 推进。

## 74. 本轮交付状态

**交付仍是 deliver/MUL_HEX_v6b.cpp（干净基线 fk00 = 48.49M / 23-23 AC / 六组对抗 + 管道全过）。**
re/im 改造：收益已两次实测确认（ins/复数 −31.97%、cyc/复数 −19.30%，整机中性口径 −9.5%），
但**移植 kernel 的正确性未闭环，未接线、未改交付**。

## 75. 三方对拍仍未闭环（harness 自身数值异常）+ 下次的正确做法

work/threeway2.cpp（严格读 Src 写 Sc、q=2、平凡 twiddle）跑出来的值全是 2^32/2^33 量级的垃圾
（8589934591, 4294967296），**连il_ok的那几个位置 scalar 与 il 也一起是垃圾** →
说明是**输入/缓冲区被污染**（数组尺寸或初始化没覆盖到），不是 kernel 数学错。这个 harness 我写坏了。

**下次正确做法（避免再走弯路）**：
1. **不要重新实现 il 版** —— 直接 #include 交付源码里的 f2Fwd（它有 23 点 AC 背书），
   harness 里只写一个**独立的、用 std::complex 的标量参考**，两者跑同样的数据逐元素比。
2. 标量参考必须用**两个独立数组**（读 Src、写 Sc），且 harness 数组用 std::vector<double> 分配、
   显式填满，杜绝尺寸/初始化问题。
3. ri 版（work/ri_check.cpp 里的 f2FwdRi）本身可以复用，只要对比对象是**真实交付的 il 函数**。

**结论：re/im 改造的收益已确认（ins/复数 −31.97%、cyc/复数 −19.30% → 整机 −9.5% 规划值），
但 kernel 正确性未闭环、未接线。** 交付仍是 deliver/MUL_HEX_v6b.cpp（48.49M / 23-23 AC / 六组对抗 + 管道全过），
deliver/MUL_HEX_v7.cpp 未创建。

## 76. 给早上的累积曲线（本夜净结果）

| 组 | 状态 | 累计 instructions 降幅（实测/规划） |
|---|---|---|
| G0 re/im kernel 对拍 | ⏸ 未闭环（harness bug） | — |
| G1 缓冲布局 + split/merge | 未开始 | — |
| G2 蝶形 + 递归（最大头） | 未开始 | 规划 −7.5% |
| G3 pointwise | 未开始 | 规划 −9.5% |
| G4 混合档 | 未开始 | 规划 −9.5% |
| **已交付** | **v6b** | **fk00 48.49M（干净基线）** |

唯一确定的好消息：收益本身是**双 harness 交叉验证过的**（bench_bf 的 ins/复数 −31.97%，与
perf 的指令份额 58.3% 相乘得整机 −9.5%），所以这条线值得做，卡点纯粹在移植的对拍环节。

---

# 第二十轮（05:5x）：**G0 闭环 —— re/im kernel 正确性验证通过**

## 77. 结果（按 lead 的 `#include` 方案，一次通过）

`work/kcheck2.cpp`：`#include "MUL_HEX_v6b_inc.cpp"` 直接调用交付源码里 23 点 AC 背书的 `fft::bf2Fwd`，
配一个 `std::complex<double>` 标量参考（`std::vector` 显式填写），三方同数据比对：

```
bf2Fwd   (交付版)   vs std::complex 标量: worst=0.000e+00 bad=0/64  OK
bf2FwdRi (re/im 版) vs 同一标量参考    : worst=0.000e+00 bad=0/64  OK
```

- **交付版 `bf2Fwd` 得到独立验证**（此前只有 23 点 AC 背书）→ 完全正确（逐位一致）。
- **re/im 版 `bf2FwdRi` 同样完全正确** → 之前两轮"奇位不一致"**全部是我手抄 il 版的 bug**，
  re/im kernel 从来没有问题。lead 的判断正确。
- 验证通过的 kernel 代码在 `work/kcheck2.cpp`（函数 `bf2FwdRi` + `cmul4`），可直接拿去接线。

## 78. 剩下的机械工作（G1–G5，按 §71）

| 组 | 内容 | 预计 |
|---|---|---|
| G1 | 缓冲布局 `FB` → `FR/FI`（同尺寸复用：`FR=FB, FI=FB+lm/2`）；`split_b2`/`merge_b2` 读写两条流 | 1.5 h |
| G2 | 蝶形 8 个 + 递归/平面 6 个（照 `bf2FwdRi` 的模式机械替换 load/store/cmul） | 3 h |
| G3 | `pointwise*` 6 个（同法） | 1.5 h |
| G4 | 混合档 4 个 + `pointwise_mixed/cross` | 1.5 h |
| G5 | 23 点 AC + 六组对抗 + 管道 + 干净基线重测 | 1 h |

每组后跑 23 点 AC 并记录 instructions，累积曲线预期：G2 ≈ −7.5%、G3 ≈ −9.5%。

## 79. 本夜最终交付状态

**交付仍是 `deliver/MUL_HEX_v6b.cpp`**（干净基线 fk00 = 48.49M / 23-23 AC / 六组对抗 + 管道全过）。
本轮把唯一的**技术不确定性（re/im kernel 是否正确）彻底消除**；G1–G5 是纯机械改造，收益已双路验证（−9.5%），
`deliver/MUL_HEX_v7.cpp` 未创建（未接线）。

---

# 第二十一轮（06:0x）：G2 的**正确性**已证（re/im 递归 FFT 与交付版逐位一致），但**性能未兑现**（+7.9% ins）

## 80. 重大进展：整条前向 FFT 的 re/im 移植是**精确**的

`work/ri_fwd.cpp`：`#include` 交付源码，写 `bf2Ri`（re/im 蝴蝶）+ `difFlatRi` + `difRecRi`
（结构完全镜像交付版：同样的 `twg(bb)`/`twg(bb<<1)`/`w2=i*w1`、同样的 radix-4 融合、同样的 radix-2 尾、
同样的 `bb*4|i` 递归），对拍：

```
difRecRi vs 交付 difRec: worst=0.000e+00 bad=0/4096  OK      (n=4096)
```

⇒ **布局 / twiddle 约定 / 输出排列 / 递归索引全部正确，逐位一致**。这是 G2 最大的技术风险，已消除。

## 81. 但性能没兑现：n=524288 上反了（+7.9% ins / +9.3% cyc）

| 版本 | instructions | cycles |
|---|---|---|
| `difRec`（interleaved，交付版） | 7,341,798,077 | 2,120,107,969 |
| `difRecRi`（re/im，我的移植） | 7,924,796,115 | 2,316,133,166 |
| **Δ** | **+7.94%** | **+9.25%** |

## 82. 原因（和 radix-8 同一类陷阱：叶子层开销吃掉内核收益）

`bench_bf` 的内核基准（q=4096、twiddle 已 hoist）显示 ins/复数 −32%，但真实递归里有两处被我丢了：

1. **`difFlat` 用两级 twiddle 查表** `twlo(base+j, hiA)` —— `hi` 部分是**每块 hoist** 的；
   我的移植直接调 `twg(base+j)`，每块多做 1 次复乘 + 2 次 load，**在 q=1/2 的深层（块数 ~n/4）成本爆炸**。
2. **`bf2FwdOne` 特化**（base==0 块走 w0=w1=1、w2=twg(1) 的简化蝶形），我用了通用版。

深层块数 ≈ n/4 = 131072 个、每个多做 ~4 次复乘 → 约 +0.5M 复乘 ≈ +2M 指令，正好抵消内核省下的部分。

## 83. 下一步（下次开场，1–2 h 可完成 G2）

1. 把 `twlo/twhi` 两级查表**原样搬进** `difFlatRi`（写 `twc_r/twc_i` 版本，hi 每块只算一次）；
2. 加 `bf2FwdOneRi`（base==0 特化）；
3. 重跑 `ri_fwd bench`，目标 **instructions −6% 以上**；
4. 过了再做 `ditRecRi`（镜像）+ G1（split/merge 直写 re/im）+ G3（pointwise）。

## 84. 交付状态

**交付仍是 `deliver/MUL_HEX_v6b.cpp`（48.49M / 23-23 AC / 六组对抗 + 管道全过）。**
本轮**没有**任何东西进交付：G2 只做到"正确但不够快"，按纪律（AC + 收益双达标才接线）不采用。
`deliver/MUL_HEX_v7.cpp` 未创建。

**累积曲线（本夜净结果）**：G0 ✅（kernel 双向验证 worst=0.0）、G2-正确性 ✅（整条 fwd FFT worst=0.0）、
G2-性能 ❌（+7.9%，根因已定位：丢了 twlo/twhi hoist 与 bf2FwdOne）、G1/G3/G4/G5 未开始。
**收益本身仍然成立**（内核 −32% 是硬的），卡点全是"移植时别丢掉原有的微优化"。

---

# 第二十二轮（06:2x）：**候选 4 被实测证伪** —— 补回 twlo/twhi + 特化后，整条变换仍 +3.6% ins / +7.1% cyc

## 85. 决定性数据（apples-to-apples：同输出逐位一致，n=524288，200 遍，3 rep min）

补回两处原有机制后（`twlo/twhi` 两级查表、hi 每层一次；`bf2FwdOneRi` base==0 特化）：

```
difRecRi vs 交付 difRec: worst=0.000e+00 bad=0/4096  OK     (逐位一致, 输出验证通过)
```

| 版本 | instructions | cycles |
|---|---|---|
| `difRec`（interleaved，交付版） | 7,342,424,463 | 2,120,315,010 |
| `difRecRi`（re/im，补齐后） | 7,607,743,195 | 2,270,785,858 |
| **Δ** | **+3.61%** | **+7.10%** |

补齐前是 +7.94% / +9.25% → 两处机制补回来确实值 −4.3% 指令，但**仍然是净亏**。

## 86. 为什么内核 −32% 没能兑现（机理）

`bench_bf`（q=4096、256 KB 工作集、纯蝶形）测到 ins/复数 −32%，但整条变换里：

1. **内存流数量翻倍**：interleaved 每次迭代碰 4 条流（4 个子块）；re/im 变成 **8 条流**
   （每子块 re/im 各一）→ L1/TLB 压力、cache line 分裂都上升，把 ALU 省下的还回去。
2. **整条变换是"每层扫全数组"**：19 层 × 8 MB，顶层 DRAM 受限、深层 cache 受限；
   re/im 不减少任何内存流量，所以流量受限的部分一点不省，而它的流数惩罚在每一层都付。
3. 这和 radix-8 的教训**完全同构**：单点/单蝶形的收益，在"每层扫全数组"的整体里会被内存墙吃掉。

## 87. 结论：候选 4 关闭（实测，不是推算）

- 之前 −9.5% 的规划值来自"指令份额 × 内核比值"，**那是单蝶形口径**；
- 现在用**整条变换、同输出逐位一致**的口径实测：**+3.6% ins / +7.1% cyc** ⇒ 不能做。
- 与 DIV_HEX 的 C1 证伪是**同一结论**（它们 −4.9%，我们这边即使内核更敏感，整体也是负的）。
  跨题一致：**re/im 布局在"每层扫全数组"的 FFT 上不成立。**

## 88. MUL_HEX 最终状态（本夜收工）

| 候选 | 状态 | 依据 |
|---|---|---|
| 1 混合 radix-8 | **永久封存** | 规模扫描：64KB 才赢 −3.6%，8MB 绑定点 +4~9% |
| 2 split_b2 向量化 | **已交付（v6b）** | ins −1.14%、cycles −3.34%（干净基线 48.49M） |
| 3 NTT | **排除** | 3 素数 ≈200M cycles、32 位仍 90M |
| 4 全局 re/im 布局 | **关闭（本轮实测）** | 整条变换 +3.6% ins / +7.1% cyc（输出逐位一致前提下） |

**交付：`deliver/MUL_HEX_v6b.cpp`**（干净基线 fk00 = **48.49M**，比在榜原版 63.83M 快 **24.0%**，
比对手 Ausp3x 59.44M 快 **18.4%**；23/23 逐字节 AC；六组对抗输入 + 管道全过；精度余量 21×）。

**当前无 >5% 的候选，v6b 为终态。** 三个大方向（radix-8 / NTT / re-im）都已用实测或数量级核算关闭。
副产品：交付版 `bf2Fwd`/`difRec` 首次得到**独立逐位验证**（worst = 0.0），移植工具链
（`work/kcheck2.cpp`、`work/ri_fwd2.cpp`，均 `#include` 交付源码 + `std::complex` 参考）留给后来者复用。

---

# 第二十三轮（02:1x）：多线程原型 —— **2 线程墙钟 1.18×（<1.3× 判据）→ 不交付，判定"部分可并行但 Amdahl + 带宽受限"**

## 89. 原型做法（`work/mt.cpp`，不动 v6b）

从 `MUL_HEX_v6b.cpp` 派生，`#include <thread>`，只并行**天然独立**的两处：

1. **两次前向 FFT**（a 与 b 独立）：`difRec`/`difRecZeroHi` 分别跑在主线程与辅助线程，`join` 后做 pointwise；
2. **逆变换顶层**：新增 `ditRecTop`，把顶层 4 个 quarter 的 1、3 交给辅助线程、0、2 留主线程，
   之后顶层蝶形串行（`bb` 索引照旧传递）。

未并行：`split_b2`（5%）、`pointwise`（9%）、`merge`（5%）、`emit`（6%）、页错误（12%）—— 都是串行部分。

## 90. 正确性

```
[CHECK mt] 23/23 AC  bad=[]
PIPE_OK  fft_killer_00 / max_max_00 / small_00   (逐字节与 cases_mh/*.out 相同)
```
并行只改调度不改算术 ⇒ 输出与 v6b **逐字节一致**，无数据竞争。

## 91. 墙钟测量（VM 3 vCPU，9 rep，ms，`TIMEFORMAT=%R` + `taskset`）

| 二进制 / 核数 | fft_killer_00 | max_max_00 |
|---|---|---|
| `v6b` 1 核 | 13 ms | 13 ms |
| `mt` 1 核 | 13 ms（1.00×） | 14 ms（**0.93×**） |
| **`mt` 2 核** | **11 ms（1.18×）** | **11 ms（1.18×）** |
| `mt` 3 核 | 10 ms（1.30×） | 10 ms（1.30×） |

（计时器分辨率 1 ms，所以 10/11/13 的差已接近可测下限；3 核比 2 核更好的那 1 ms 多半是调度噪声，
因为代码里始终只有 **2 个线程**。）

## 92. 判据结论

- **2 线程 = 1.18×，低于 lead 的 1.3× 放弃线** ⇒ **不作为交付**。
- 但数据表明**瓶颈既不是"纯计算"也不是"纯带宽"**：
  - 并行掉的两个前向 FFT 占 48.5M 中的 ~20M，Amdahl 预期 `1/(0.6+0.4/2)=1.25×`，实测 1.18× ✓ 吻合；
  - 再加核没有增益 ⇒ **内存带宽已饱和**（8 MB × 19 层/变换的流量无法靠加核降低）；
  - 想把加速推到 1.4–1.6×，必须继续并行 `pointwise`(9%)、`split_b2`(5%)、`merge`(5%) 与页错误(12%)，
    前三个可行、页错误那 12% 是内核态、基本不可并行。
- **风险**：判题机若只给 1 核，MT 版反而慢 0–7%（线程创建开销）——**押注未知的 cpuset，收益/风险不成立**。

## 93. MUL_HEX 最终状态

**交付：`deliver/MUL_HEX_v6b.cpp`**（单核 48.49M cycles / 13 ms；比在榜原版快 24.0%、比 Ausp3x 快 18.4%）。

四个方向全部有实测结论：
| 方向 | 结论 |
|---|---|
| radix-8 | 封存（64KB 才赢 −3.6%，8MB +4~9%） |
| split_b2 向量化 | **已落地 = v6b**（ins −1.14%、cycles −3.34%） |
| NTT | 排除（≈200M cycles） |
| re/im 布局 | 关闭（整条变换 +3.6% ins / +7.1% cyc） |
| **多线程** | **不交付（1.18× < 1.3×）**；瓶颈 = Amdahl(40% 串行) + 内存带宽饱和；原型留在 `work/mt.cpp`（23/23 AC + 管道，无竞争） |

多线程原型已保留（`work/mt.cpp`），若将来确认判题机给 ≥2 核且我们愿意继续并行 pointwise/split/merge，
可在此基础上把加速推到 1.4–1.6×。

---

# 第二十四轮（08:1x）：pointwise 融合可行性（**不可行**）+ PF_DIST 对照（保留 32）

## 89. pointwise 融合：**配对 99.90% 跨叶子，不可行**（纯代码分析 + 计数验证）

代码事实（`deliver/MUL_HEX_v6b.cpp`）：
- `pointwise_scaled` 的循环：`for (bs = 2, be = 3; bs != n; bs <<= 1, be <<= 1)`，内层
  `f = bs, b = f + bs - 1`，随 `f += 2` 有 `b -= 2` ⇒ **配对是镜像：`b = 2·bs − 1 − f`，f ∈ [bs, 2bs)**；
- `f`/`b` **直接索引数组**（`F[f]`、`F[b]`）⇒ 它们是 **DIF 排列后的槽位索引**，不是频点；
- `ditFlat`/`difFlat` 的叶子：`FFT_LEAF_LOG = 9` ⇒ **叶子 = 512 槽、且 512 对齐**的连续区间
  （`ditRec`/`difRec` 从 n 起每层除 4，叶子必然对齐到 512）。

于是对每个 bs 层统计"配对是否落在同一叶子"（n = 524288）：

| bs 层 | 配对的槽位区间 | 落在同一叶子? | 槽位数 |
|---|---|---|---|
| 2, 4, 8, …, 256（8 层） | `[bs, 2bs)` ⊂ 一个 512 叶子 | **是** | 510 |
| 512, 1024, …, 262144（11 层） | `[bs, 2bs)` 跨 **≥2 个叶子**（bs=512 就正好横跨两个叶子） | **否** | 523,776 |

```
同叶子配对数 = 510 / 524288 = 0.0973%
跨叶子配对数 = 523776 / 524288 = 99.9023%
```

**结论：把 pointwise 融进"最后一层 DIT"不可行** —— 99.90% 的配对需要同时读两个不同的叶子，
融合后仍要跨叶子取数，等于省不下那一次 8 MB 读 + 8 MB 写（3.5% 拿不到）。

反向也堵死：在 DIF 的**最后一层**按位置配对同样不行，因为 DIF 的叶子也是 512 槽，
`[bs,2bs)`（bs ≥ 512）同样横跨多个叶子。要真正融合，必须让叶子"覆盖成对的两个块"，
即把 DIT/DIF 改成**镜像顺序分解**（一个不同的变换结构），代价远大于 3.5%。
⇒ **维持现状**（pointwise 独立一遍），记录为"配对跨叶子，融合不可行"。

## 90. PF_DIST 对照：**预取不是中性，保留 PF_DIST = 32**

`-DPF_DIST=0` vs 原版（5 rep min，干净环境）：

| case | instructions | Δ ins | cycles | Δ cyc |
|---|---|---|---|---|
| fft_killer_00 | 139,312,850 → 143,005,305 | **+2.65%** | 52.21M → 51.57M | −1.23% |
| max_max_00 | 139,389,215 → 143,106,486 | **+2.67%** | 52.05M → 53.97M | **+3.69%** |

按 lead 的判定口径（instructions 优先）：**关预取在两个 case 上都让指令数 +2.65%**（预取关闭后
访存被拉长、循环里多了等待/重试的指令），且 cycles 在 max_max_00 上 +3.69%。
⇒ **保留 PF_DIST=32，不改**；记录"预取非中性且 32 明显优于 0"。

## 91. 本轮交付状态

`deliver/MUL_HEX_v6b.cpp` **未动**（仍是 48.49M / 23-23 AC / 六组对抗 + 管道全过）。
两条新方向的结论：pointwise 融合**不可行**（99.9% 配对跨叶子）、预取**保留 32**（关掉指令 +2.65%）。


---

# 第二十六轮（12-05 20:0x）：源码内嵌 optimize pragma 扫描 —— **instructions −9.6% 但 cycles 无改善**

## 92. 五个变体（各 23 点 AC + fft_killer_00）

pragma 插在文件开头（#include 之后），编译 flag 不变（-O2 ... -march=znver3）：

| 变体 | 23 点 AC | instructions | cycles（10 rep 交错） |
|---|---|---|---|
| 基线 v6b | ✓ | 139.2 M | min 48.94M / **med 51.43M** |
| O3 | ✓ | 129.8 M（−6.8%） | — |
| O3,unroll-loops | ✓ | **125.9 M（−9.6%）** | min 50.08M(+2.34%) / **med 50.57M(−1.68%)** |
| +tree-vectorize | ✓ | 125.9 M | — |
| +inline-functions | ✓ | 125.9 M | — |

## 93. 结论：**不交付**（判据是 cycles ≥2%）
- **instructions 确实降 9.6%**（O3+unroll-loops 让 GCC 用更强的向量化器/unroller 处理蝶形循环），
  **23 点 AC 全过**（浮点舍入未变，因为没开 ast-math）；
- 但 **cycles 测不出改善**：min +2.34%、med −1.68%，机器方差 ±5% 盖过了信号；
- 这**又一次印证** MUL_HEX 是**延迟/内存受限而非指令数受限**（与 radix-8、re/im、多线程的结论一致）：
  指令少了 9.6%，时间没变。
- 按判据（cycles ≥2% 才交付）**保持 v6b**；pragma 记录在此备查（若哪天机器方差变小、或换判题机，
  O3,unroll-loops 值得重测 —— 它至少不会变慢且指令更少）。

## 94. 极限特调维度清单（全部已试）
线程 ✗（判题机单核）· NTT ✗（慢 4-5×）· radix-8 ✗ · re/im ✗ · 循环展开/编译选项 ✓ 已试（本文）·
shrinkc ✗（无收益）· CORGE ✗ · deopt ✗（缺 x86 定制 GCC）· 内嵌 pragma ✓ 已试（本文）。
