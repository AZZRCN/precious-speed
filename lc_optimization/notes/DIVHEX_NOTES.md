# DIV_HEX 优化笔记（2026-12-04 → 2026-12-05）

接手时的状态：`deliver/DIV_HEX_v2.cpp`（在榜原件 + `FFT_LEAF_LOG=11` + mmap 读入），28/28 AC。
对手 Ausp3x 源码 `_lc/src/414628_..._0.028s.cpp`（275KB，CompProg 库）。

**所有数字都在同一台 VM（192.168.1.55，i7-11370H）、同一 flag
`g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3` 下实测；每点 3–5 次取最小。**

---

## 0. 结论速览

> **稳健性：v4 稳健性 OK，六组 × 84 case × 3 binary 逐字节一致（详见第 12 节）。**
> **re/im FFT：局部版已实现并证伪（instructions +3.8%）；**
> **⚠️ 方法论教训（2026-12-05，比收益本身值钱）：源码层数 uop 会被 `-O2` 的固定开销打脸。**
> 我按源码数出 interleaved 蝶形 32 uops / re/im 24 uops（每 8 复数）⇒ 预测 **−25%**；
> 独立 harness 用 `perf instructions` 实测只有 **−9.22%**（8.7799 → 7.9706 ins/复数）。
> 原因：两个循环都带大量**与布局无关、按每复数摊销**的地址计算/寄存器搬运/循环开销
> （实测每次迭代 ~70 条 vs 源码 uop 计数 ~32），把纯 ALU 的节省稀释掉了。
> **规则：这类"每复数固定开销大"的内核，判据只能用 `perf stat -e instructions` 的实测对比，
> 不许用源码 uop 计数或 callgrind 之外的静态推算。**
> （re/im 变换本身已验**逐位精确**，失败只在收益量级。）
> **re/im 全局布局已评估并封存：32 函数/140 调用点、无安全中间态、且按 instructions 仍差 ~20%，收益不足以覆盖风险。交付版 = v4。**（详见第 10 节）

**⚠️ 测量口径（2026-12-05 实测定标，非常重要）**
同一 binary、同一输入、同一 core，连续跑 12 次：**instructions 恒定（238.8–239.0 Mi，抖动 0.03%），
但 cycles 在 93.8M–130.1M 之间跳（极差 38.7%，中位 97.8M）**。
→ 本 VM 现在有严重的 host 侧争抢/降频，**cycles 无法分辨 5% 以内的差异**。
→ **一切 <5% 的判定必须以 instructions 为准**，cycles 只能看 min-of-many 的趋势。
→ 另外我踩过一个坑：早期挂起的死进程（`dh_y51l10`/`dh_y51g` 各占满 1 核，最长挂了 1h25m）
   把 3 vCPU 全占满，导致那一段所有 cycles 数据整体抬高 ~10%。**每次测量前先 `ps` 确认 VM 空闲。**

**绑定点（instructions 为确定性指标；cycles 取 min-of-8，仅供参考）**

| 点 | v3 (CYCB51, 有悬崖) | **v4 (balanced, 无悬崖)** | v3_safe (CYCB50) | v4 vs v3 (ins) |
|---|---|---|---|---|
| length_ratio_integer_00 | 222.3Mi | 224.3Mi | 253.7Mi | +0.9% |
| lri01 | 238.8Mi | 240.6Mi | 256.7Mi | +0.8% |
| lri02 | 234.6Mi | 236.3Mi | 234.6Mi | +0.7% |
| lri03 | **253.3Mi** | **223.0Mi** | 254.2Mi | **−12.0%** |
| lri04 | 241.6Mi | 243.1Mi | 241.2Mi | +0.6% |
| a_max_b_random_02 | 206.4Mi | 201.1Mi | 207.3Mi | −2.6% |
| **28 点最大（= judge 口径）** | **253.34Mi**（lri03） | **243.10Mi**（lri04） | 256.65Mi（lri01） | **−4.0%** |
| **28 点合计** | 2768.9Mi | **2744.1Mi** | 2819.1Mi | **−0.9%** |

- **v4 = 唯一交付版**：28/28 AC，无精度悬崖，judge 口径最大点比 v3 低 4.0%、比 v3_safe 低 5.3%。
- v4 在 lri00/lri01/lri02/lri04 上比 v3 贵 0.6–0.9%（balanced 分裂的额外指令），
  但在 v3 的最慢点 lri03 上省 12.0%、amax02 上省 2.6% → 最大值反而下降。
- cycles 参考（min-of-8，噪声大）：v4 lri00≈94.5M / lri01≈98.1M / lri03≈86.8M；
  v3 对应 92.1M / 98.6M / 95.1M。
- **LC 显示的 Time 是单点最大值，不是总和**（证据见下）。
- 交付：`deliver/DIV_HEX_v4.cpp`（唯一版）；旧的 `v3`/`v3_safe` 保留作对照，**v3 已证有精度 bug，不要用**。


---

## 1. 复现基线（实测）

`DIV_HEX_v2.cpp` → `bin/DIV_HEX_v2`：**28/28 逐字节 AC**，
lri00 = 102.94M / 258.8Mi 指令 / 1079 缺页；lri01 = 102.39M；a_max_b_random_02 = 93.19M。

Ausp3x 同 flag 重编（`-march=znver3`，他的 `#ifdef __AVX2__` 生效）：
lri00 = **74.63M / 179.6Mi 指令 / 1655 缺页** → 我们慢 **1.38x（38%）**，与交接信息一致。
注意他的指令数只有我们的 **69%**，但 IPC 相近（0.40 vs 0.42）——差距是"干的活多少/每点效率"，不是乱序能力。

### 1.1 测试点形状（实测解析，决定走哪条路径）

| 点 | T | 形状 |
|---|---|---|
| length_ratio_integer_00 | 2 | 66667 limb ÷ 33334 limb（比值 2）→ **BZ** |
| lri01 / 02 / 03 / 04 / 05 | 2 | 比值 3 / 5 / 10 / 20 / 50 → **BZ** |
| a_max_b_random_00/01/02 | 1 | 100000 limb ÷ 15078/38595/51507 → **BZ** |
| max_00/02, large_*, r_nearly_zero_02 | — | 等长 → **Knuth D**（不参与绑定） |
| small_00 (576k 例), medium_00, r_near_zero_00 | — | 全 u64 快路径 |

→ **DIV_HEX 的真实战场只有 8 个点，全部走 `bz_divide`（Burnikel-Ziegler + Barrett）。**

---

## 2. Ausp3x 为什么快（源码逐行分析 + 实测验证）

### 2.1 他不是"同一算法调参更快"，而是**除法分发策略完全不同**

他的阈值表（`__AVX2__` 分支，第 45–51 行）：
```
KARATSUBA=28 KARATSUBA_SQR=40 TOOM3=128 TOOM3_SQR=128 TRUNC=32
FFT=96 FFT_SQR=80 NEWTON_DIV=160 NEWTON_LONG=96 CACHED_DIV=96 CACHED_MOD=64
SCALED_TREE=80 CYCLIC_REM=24 CYCLIC_REM_LOG=2 UNBALANCED_FFT=5 UNBALANCED_FFT_BIG=7
SPECTRUM_MUL=32 BINARY_GCD=96 CACHED_RATIO=4 NTT_WORK=7
BURNIKEL=48 KNUTH_Q=8 KNUTH_FRESH=6144 KNUTH_CACHED=2048 FRESH_DIV=256
FRESH_CYCLIC=3 HENSEL=64 HALFGCD=2048 RADIX=64 PRINT_LEAF=16
```

他的 `divRem`（第 1538–1562 行）分发：
```
m < BURNIKEL(48) 或 qn < knuthGate(m,cached)        -> Knuth D
cached (调用方预置了 Divisor)                        -> divBlocks
2*qn >= m 且 m < (qn>=4m ? NEWTON_LONG=96 : NEWTON_DIV=160) -> Burnikel-Ziegler 递归
否则                                                -> divBlocks（分块 Newton 商估计）
```
对我们绑定的形状（m=nb=33334、qn=33334）：
`qn=33334 >= 4m?` 否 → 判 `m < NEWTON_DIV=160`？否 → **不进 BZ**，落到 `divBlocks`：
`nb_blocks=2, blk=16667`，先 `Divisor::prepare`（用 **倒数的前 k=blk+1 个字**，不是全长倒数），
然后每个块做 1 次 `top(t=16667) × v(blk)` 的 FFT 乘 + 1 次环形 `qe(16667) × d(33334)` 修正。

我们对应形状走的是 `bz_divide`：块长 n=33792 的 **Barrett**，先做 **全长 Newton 倒数**
`invertappr(BS, n=33792)`，再每块 2 次乘。

**结论：算法路线不同（他是"短倒数 + 分块商估计"，我们是"全长倒数 + Barrett"）。**

### 2.2 但实测证明"改路线"不是主因——**总 FFT 工作量几乎相同**

我给他和我们的 `fftForward`/`fftProduct`/`mul_fft`/`fm_mul`/`cyc_mul_fixed` 都插桩计数
（`trans` = 变换次数，`pts` = Σ 变换长度(doubles)，`work` = Σ lm·log2(lm)）：

| 点 | 我们 trans / pts / work | Ausp3x trans / pts / work |
|---|---|---|
| lri00 | 82 / 4.98M / **84.5M** | 100 / 4.89M / **80.0M** |
| a_max_b_random_02 | 45 / 4.16M / 74.4M | 55 / 3.89M / 67.5M |
| lri01 | 90 / 5.50M / 93.8M | 108 / 5.74M / 94.5M |

→ FFT 总工作量差异只有 **±6%**。**所以 38% 的差距不是"算法多做了一倍的乘法"。**

### 2.3 真正的差距：**每点 FFT 效率**（已用微基准隔离）

把两边的乘法器单独拎出来（`#define main xxx` 后 include 对方源码，直接调
`mulg` / `infint_detail::mulAny`，同一 flag，rdtsc 计时，取最小）：

| n (limb) | 我们 | Ausp3x | 比值 |
|---|---|---|---|
| 4096 | 718k | 710k | 1.01 |
| 8192 | 1432k | 1487k | **0.96（我们赢）** |
| 16384 | 4064k | 3209k | **1.27** |
| 16667 | 4073k | 3237k | **1.26** |
| 33334 | 8391k | 6875k | **1.22** |
| 66667 | 18977k | 18933k | 1.00 |
| 100000 | 33424k | 25324k | **1.32** |

关键：**FFT 长度选得一模一样**（用他的 `fftPlan` 探针实测）：
n=33334 → 双方都 327680 doubles（r=5, k=14）；n=16384 → 双方都 163840。
**同样的点数，我们每点贵 22–27%。** 纯 2 幂档（n=8192, lm=65536）我们反而更快 →
短板在**混合 radix-3/5 档 + 逆变换/点乘**这一段，以及 `split_b2`（占 9.7%）/`pointwise_mixed`（7.6%）。

他的 FFT 内核特征（可借鉴，但改写风险大）：
- re/im **分离数组**、radix-4 AVX2（每向量 4 个 double = 4 点）、叶子 2^11、`pass4/pass2/tail8` 尾部全展开；
- radix-3/5 用 `column` 做顶层单级列变换；
- 复乘用 `fmsub`/`fmadd`（每 4 点 6 uop），我们 `cmul4` 是 `unpacklo/unpackhi + mul + fmaddsub`（约 2 uop/复乘），
  差距主要在 **shuffle 压力**（每复乘 2 条 `vunpck*`，Zen3 只有 2 个 shuffle 口）；
- **他还用了 "balanced（有符号）k-bit 分裂"**：`x_j = d_j + b_{j-1} - 2^k b_j`，`|x_j| ≤ 2^(k-1)`，
  系数上界小 4 倍（2 bit 精度余量）——这是他能用更激进档位的根本原因（见第 4 节）。

### 2.4 他的弱点（我们已超过的点）
`lri02` 他 95.5M 而只有 88.9M；`lri03` 他 76.1M vs 我们 91.8M……他也有锯齿。
他的最慢点是 lri02，我们的最慢点是 lri03。

---

## 3. 采纳的改动（每条都有独立实测）

### A. THP 真正落地：大缓冲补齐到 2 MiB 整数倍 + 补 hugify(FMG3/FMG4) —— 采纳
**推翻了 QUEUE/HANDOVER 的"本 VM THP 从未生效"结论。** 实测探针：64 MiB、`aligned_alloc(2MiB)` + `madvise(MADV_HUGEPAGE)` + 全量 touch
→ `AnonHugePages = 65536 KiB`（100% 覆盖）。`/sys/.../enabled = [madvise]`。

原代码的问题：所有数组虽然 `alignas(2MiB)`，但**尺寸不是 2 MiB 整数倍**
（A/B/Qout/Rout = 4.8 MB、AN/AS = 9.6 MB、BS = 9.2 MB、inbuf 20 MiB+256、outbuf 10 MiB+256），
导致 madvise 的 VMA 尾部退化；且 `FMG3`/`FMG4` **根本没有 hugify**（FMG3 是 cyc_mul_fixed 的常驻表）。
实测原版 `AnonHugePages = 32768 KiB / Rss 43580 KiB`（只有 3/4 落大页）。

改动：把每个大数组补齐成 2 MiB 整数倍（L3=786432 limb=6 MiB，L10=1310720 limb=10 MiB，
INBUF_TOTAL=22 MiB，OUTBUF_TOTAL=12 MiB），并补 `hugify(FMG3/FMG4)`。

| | lri00 | lri01 | a_max_b_rnd_02 |
|---|---|---|---|
| 缺页 | 1080 → **443** | 1172 → **663** | 2240 → **1218** |
| cycles | 103.07M → **101.09M (−1.9%)** | 103.43M → **101.41M (−2.0%)** | 93.92M → **90.64M (−3.5%)** |

### B. 去掉 libstdc++ 启动开销 —— 采纳（−2.1% 合计）
DIV_HEX 里 `std::vector`/`std::complex`/`std::polar` 只被**默认关闭的 split-radix 实验代码**和
`MR_Tw`/`MR_Q` 用到，但 `std::vector<u32> g_pi_cache[32]` 是全局对象 → **32 个全局构造函数** + 链接 libstdc++。

改动：
1. `resize()` 里 `std::polar(1.0,θ)` → `std::sin/std::cos`（数学等价，位级一致）；
2. 删除整块 split-radix 实验代码（`g_sr` 默认 false，永不触发）；
3. `MR_Tw` 的两个 `std::vector<cpx>` → 定长 `alignas(64) cpx[2048]`（上限可证：lm ≤ 2^23 ⇒ m ≤ 2^22 ⇒ H,NH ≤ 2^11）；
4. `MR_Q` 的两个 `std::vector<u32>` → `malloc` 缓冲（libc）；
5. 删掉 `<complex>` `<vector>`。

`ldd`：`libstdc++` 消失（4 个动态库 → 3 个：libm/libgcc_s/libc）。

| | lri00 | lri01 | a_max_b_rnd_02 |
|---|---|---|---|
| cycles | 101.98M → **98.84M (−3.1%)** | 101.09M → **99.71M (−1.4%)** | 90.26M → **88.70M (−1.7%)** |
| 指令 | 256.1M → 253.5M | | |

（与 lead 在 MUL_HEX 实测的 1.77M cycles/次 同源。）

### C. `FFT_LEAF_LOG` 重扫：11 → **10** —— 采纳（合计 −0.5%，绑定点 −0.8%）
| LL | lri00 | lri01 | a_max_b_rnd_02 | 合计 |
|---|---|---|---|---|
| 11（v2 默认） | 99.44M | 99.63M | 88.89M | 287.96M |
| **10** | **98.61M** | **98.86M** | 89.04M | **286.51M** |
| 12 | 99.96M | 100.40M | 89.93M | 290.29M |
| 9 | 98.89M | 99.79M | 90.00M | 288.67M |

### D. 环形卷积精度预算 `CYCB` 50 → **51** —— 采纳（**最大单项：lri00 −9.2%**），**但有精度悬崖（见 4 节）**
`pick_cyclic` 的判据是 `d·2^(2k) ≤ 2^CYCB`（d = 单操作数非零 digit 数）。
提到 51 后，lri00 的商估计块从 **L=163840 / k=16（混合 radix-5 档）** 变成
**L=131072 / k=17（纯 2 幂档）**：点数 −20% *且* 从混合档换到更便宜的纯 2 幂档。插桩实测：

```
CYCB=50: n=33794 L=163840 k=16 mc=40960
CYCB=51: n=33794 L=131072 k=17 mc=34816     <- 正好是 −20% 点数 + path 2
CYCB=50: n=6531  L=32768  k=17
CYCB=51: n=6531  L=24576  k=18              <- −25%
```

| | lri00 | lri01 | a_max_b_rnd_02 | 合计 |
|---|---|---|---|---|
| CYCB=50 | 98.89M | 99.08M | 88.67M | 286.64M |
| **CYCB=51** | **89.82M (−9.2%)** | **92.63M (−6.5%)** | 88.15M (−0.6%) | **270.60M (−5.6%)** |
| CYCB=52 | 89.97M | 92.54M | 88.02M | 270.54M（=51，无额外收益，且更危险） |

---

## 4. 精度悬崖（必须知道，实测）

`CYCB` 是**经验安全边界**，不是证明。实测：

- **CYCB=52 → `a_max_b_random_02` 输出 DIFF（错）**。所以 51 就是这条代码的安全上限。
- **CYCB=51 → 对"全 F"输入（每个 digit 都取最大值 2^k−1，卷积系数上界被拉满）会退化**：
  构造 `adv.in`（45 个 query，含 `F*1066666 / F*533333`，即 lri00 的全 F 版本）：
  - CYCB=50 版：0.4 s 完成，输出 11,154,920 B；
  - **CYCB=51 版：>100 s 不结束**（改正循环里 `Z` 变成天文数字，`for(;;)` 每轮只减一个 BS）。
  - 逐 query 拆开测：**q000/q001/q002/q003 四条（全 F 最大值 digit）在 51 下 DIFF 或超时**，
    其余 41 条完全一致。
- 官方 28 点的数据是**随机 hex**，永远不会触发这个最坏情形 → **28/28 逐字节 AC 已实测**（见 5 节）。
- 判定机 CPU/编译差异**不会**引入新风险：判题机是 Zen3 + `-march=native` ≡ 我们的 `-march=znver3`，
  GCC 版本相同（15.2），FFT 是手写 intrinsics（不会因 `-O2` 重排浮点），故**同输入必同位级输出**。
- 但这是"经验安全"，和交接文档里 `INV_NEWTON_BASE_THRESHOLD 64→128 造成正确性错误` 是同一类风险。

> ⚠️ 另外实测到 **VM 噪声比交接文档写的大**：同一个 binary 同一点，不同批次可差 8%
> （例：Ausp3x `lri02` 先测 95.5M、后测 86.5M）。**任何 <5% 的结论必须 5 次以上取最小再下判断**，
> 本轮所有采纳/否决都在同一批次内做了 A/B 对照。


> **2026-12-05 更新：这个悬崖已经被 v4 的 balanced digit 方案彻底消除（见第 8 节）。**
> v3 保留作对照，**不要再提交 v3**。

**（历史）因此当时提供两个交付件**：
- `deliver/DIV_HEX_v3.cpp` = 快版（CYCB=51），28/28 AC，28 点最大 **91.8M**；
- `deliver/DIV_HEX_v3_safe.cpp` = 同上去掉 CYCB 改动（留 50），28/28 AC，28 点最大 **98.7M**，
  无精度悬崖（全 F 输入也 0.5 s 正常）。

**根治办法（= Ausp3x 的做法，未实现，建议下一步）**：balanced 有符号 digit 分裂
`x_j = d_j + b_{j-1} - 2^k b_j`，`|x_j| ≤ 2^(k-1)` → 系数上界小 4 倍（白送 2 bit），
即可在**保持 CYCB=50 的已证余量**下拿到 51 的全部收益，且不怕全 F。
代价：`split_b2`（向量 + 标量两条）+ `merge_b2` 要改成有符号累加
（`__int128` 累加 + 算术右移；已推演：Σx_j2^{kj} 精确等于原数，故模 2^64 逐字提取仍正确），
并且 `fft_len_for` 的 `c` 要 +2（多一个最高 digit），这会牵动 `pick_k` 档位，需要重新扫描。

---

## 5. 否决项（都实测过，别重试）

| 尝试 | 结果 | 判定 |
|---|---|---|
| 软件预取（bf2Fwd/bf2FwdOne/bf2Inv/bf2InvOne 各 2 条流，+512 B，写 4 个循环） | lri00 +0.1%、lri01 +0.3%、amax02 +0.9%；**指令 +12M** | **否决**（此数据形状无收益，只会多花 uop） |
| `split_b2` 去掉 `vpgatherdd` 改纯标量（探针） | lri00 102.88→104.53M（+1.6%）、amax02 +2.9% | **否决**（本文件的 gather 并非陷阱，只占 ~0.45 cyc/系数） |
| 强制 Newton 直除（`newton_ok` 改成 bit 精确判据 `qbits ≤ 64·nb−8`） | lri00 **+26%**（129.6M）、amax02 +24% | **否决**（全长倒数的 `invertappr` + 不平衡 `mulg` 比 BZ 贵） |
| `CYC=0`（关环形第二乘法，退回线性） | +15.8% / +17.3% / +17.0% | 否决（环形是核心杠杆，必须留） |
| `INVCYC=0`（invertappr 退回全长 mulg） | +22.9% / +13.6% / +20.2% | 否决 |
| `FMT=0`（退回纯 2 幂档，关混合档） | lri00 +15.8%、其余 +1.1% | 否决 |
| `BZALL=1`（na≤2nb 也强制走 BZ） | lri00 −0.6% 但 lri01 +1.1%、amax +0.9% | 否决（噪声内，不划算） |
| `BZ_CUTOFF` 32 / 48 / 96 / 128（基线 64） | 290.8 / 286.4 / 286.9 / 286.1 vs 默认 **285.8** | 否决（默认已最优） |
| `FFT_LEAF_LOG` 9 / 12 | 288.7 / 290.3 vs **286.5** | 否决 |
| `CYCB` 48 / 49 / 52 | 296.4 / 294.1 / 270.5（52 与 51 同速但**正确性 FAIL**） | 否决 48/49（更慢）、否决 52（错） |
| 软件预取 | 结论无收益仍然成立，但 +0.1~0.9% 的幅度**在 cycles 噪声内**，重新测时请以 instructions 为准 | 否决 |
| 输出大页 / 关 THP | （历史结论，本轮未推翻）ADD_HEX 上无效 | 维持否决 |

---

## 6. 剩余空间与下一步建议

1. **优先压低"最慢的那个点"**（因为 LC 取 max）：v3 现在是
   lri03 91.8M / lri01 91.1M / lri00 89.1M / lri02 88.9M / lri04 87.4M / amax01 85.3M / amax02 84.9M
   —— 前 5 个全在 87–92M 的窄带里。**任何 3% 的普适改进都直接把 max 拉到 ~88M。**
2. **最大单点机会 = balanced digit 分裂**（第 4 节）：既消除精度悬崖，又能在 CYCB=50 下拿 51 的收益；
   顺手还能把 linear 档位的 k 提高 1 档（当前 linear 预算 2^48）。
3. **FFT 内核**：`bf2Fwd` 19.1% + `bf2Inv` 10.4% + `pointwise_mixed` 7.6% + `dif5StageR/idit5StageR` 7.2%
   = 44%。按微基准，我们每点比 Ausp3x 贵 22–27%。可行方向：
   - 复乘减 shuffle：把 `cpx` (interleaved) 改成 **re/im 分离数组**，复乘变 `fmsub/fmadd` 两条、
     彻底去掉 `vunpck*`（这是他的做法，理论上 −1 uop/点·级）；
   - 混合 radix-5 档相对纯 2 幂档明显偏贵（n=16384 档比 n=8192 档每点贵 13%），值得单独审 `dif5StageR`/`idit5StageR`。
4. **`split_b2`（9.7%）**：现在是 8 路 gather + 32-bit lane。若改 FFT 为分离数组，
   split 可以直接写 re/im 分离布局，省掉一次 permute；也可做 16-byte 窗口 + `srlv_epi64`（4 系/次）。
5. 其他小项：`merge_b2` 2.7%、`__memset` 2.3%、`main`（格式化输出 `put_big`）3.3%、`parse_limbs` 1.7%。
   输出 1.07 MB/query 的 16 进制格式化已接近 1.5 cyc/byte，空间不大。

---

## 8. balanced（有符号）digit 分裂 —— v4 的核心，也是精度悬崖的正解

### 8.1 原理
非平衡表示把数写成 `N = sum d_j 2^(kj)`，`0 <= d_j < 2^k`，乘法卷积系数上界 = `d * 2^(2k)`（d = 项数）。
平衡表示 `x_j = d_j + b_{j-1} - b_j*2^k`（`b_j = [d_j >= 2^(k-1)]`, `b_{-1}=0`）满足
`|x_j| <= 2^(k-1)`，且 `sum x_j 2^(kj) == N` **精确成立**（裂项相消），
于是卷积系数上界降到 `d * 2^(2k-2)` —— **小 4 倍（白送 2 bit）**；最高位还要多一个 digit
`x_total = b_{total-1}`。这就是 Ausp3x 用同一档位却更安全的原因。

### 8.2 只用在环形乘法（hybrid），线性路径保持原样
档位收益全部来自 `pick_cyclic`（环形卷积），所以：
- 线性 `mul_fft` / `fm_*`：**完全不动**（仍是 `2^(2k)*lm <= 2^48` 的已验证路径），零风险；
- 环形 `cyc_prep` / `cyc_mul_fixed` / `cyc_mul_var`：改用 `split_bal()` + `cyc_fold()`；
- `pick_cyclic` 判据 `d*2^(2k) <= 2^CYCB` → `d*2^(2k-2) <= 2^CYCB`；
- `fft_len_for` **不加 2**（线性路径项数不变）；环形路径 `mc >= n+2` 天然留了 ≥8 个 digit 余量，
  另外 `split_bal` 里有"zlim 不够就把最高位折回末位"的兜底。

### 8.3 踩到的两个真 bug（都是"只在大数/极值上才暴露"）
1. **环形乘法的进位只处理了正值**：balanced digit 的越顶进位 `tmp` 可以为**负**。当 `B^mc ≡ 1`
   折回时，负进位必须从位置 0 **减去**；原代码 `u128 c = (u128)tmp` 会把 -1 变成 2^128-1 → 结果全错。
   修法：新增 `cyc_fold()`，正进位加、负进位减（再借位则再减 1），并把"全 1"规约成 0。
2. **`cyc_mul_var` 当时还在用无符号累加**（`u128` + `(u64)(g+0.5)`）：负 digit 直接被当成天文数字。
   这个 bug 让第一版 balanced 在 >2 万位的大数上全部 DIFF（**28 个官方点却全过**，因为它们不像全 F 那样极端）。
   **教训：改 digit 表示必须把所有消费 digit 的地方一起改；28 点 AC 不足以发现这类 bug。**

### 8.4 去掉串行依赖（`b_{j-1}` 直接从内存取）
第一版 `split_bal` 用"上一 lane 的 b"做进位链（`permitvar8x32` + `blend`），造成跨 lane/跨迭代的
串行依赖：指令只多 1.2%，但 IPC 从 2.40 掉到 2.29，cycles 反而 +6.5%。
修法：`b_{j-1}` 就是原数的**第 `j*k-1` 位**，所以每个 lane 抓一个 **k+1 bit 窗口**
（起点 `j*k-1`，bit0 = `b_{j-1}`，bit1..k = `d_j`），从内存直接拿，**完全没有进位链**；
j=0（bit=-1）单独标量处理。效果：lri01 100.59M→98.09M、lri00 97.13M→94.49M（cycles, min-of-8）。

### 8.5 精度余量实测（插桩统计每条判据的实际取值）
系数上界 = `d * 2^(2k-2)`（环形）/ `lm * 2^(2k)`（线性），对 double 的 2^53 取余量：

| 点 | 环形上界 log2 | 余量(bit) | 线性上界 log2 | 余量(bit) |
|---|---|---|---|---|
| lri00 | 50.87 | **2.13** | 46.32 | 6.68 |
| lri01 | 50.44 | 2.56 | 48.00 | 5.00 |
| lri03 | 50.92 | **2.08** | 46.32 | 6.68 |
| lri04 | 50.00 | 3.00 | 47.32 | 5.68 |
| a_max_b_random_02 | 50.50 | 2.50 | 47.00 | 6.00 |

→ 环形路径最坏 2^50.92（**≥2.08 bit 余量**），线性路径 ≥5 bit。
CYCB 提到 52 会把环形上界推到 ~2^51.9（只剩 ~1.1 bit），**所以 v4 定在 51**。

### 8.6 精度验证：两个对抗族（都逐字节比对）
1. **全 F**（每个 hex digit = F；非平衡的最坏情形，也是最早发现悬崖的输入族）：
   45 个 query（含 `F*1066666 / F*533333`，即 lri00 的全 F 版）+ `adv.in` 整文件
   → v4 与 CYCB=50 参考实现**逐字节一致**。
2. **balanced 的理论最坏情形**（每个 k-bit digit 恰为 `2^(k-1)`，使 `|x_j| = 2^(k-1)`、系数上界被拉满）：
   用 Python 构造 `N = 2^(k-1)*(2^(kD)-1)/(2^k-1)` 的十六进制串，16 个 query，覆盖 3k–1.6M hex digit、k=14..18。
   结果：**v3（非平衡 CYCB=51）输出 DIFF（真的算错）**；`v4` 与参考实现**逐字节一致**。
   → 这一条同时证明 (a) 旧 v3 确有精度 bug，(b) v4 在自己的理论最坏点上也精确。

---

## 9. THP 怎么判断 / 怎么修（lead 要求同步给其它题）

### 9.1 判断 THP 到底有没有生效（别再靠猜）
1. 看策略：`cat /sys/kernel/mm/transparent_hugepage/enabled` → 本 VM 是 `always [madvise] never`，
   即**必须显式 `madvise(MADV_HUGEPAGE)`**，否则不会自动给大页。`defrag` 是 `[madvise]`。
2. **写一个最小探针**（不要用目标程序猜）：
   ```cpp
   size_t HP = 2u<<20, N = 64u<<20;
   char* p = (char*)aligned_alloc(HP, N);   // 必须 2 MiB 对齐
   madvise(p, N, MADV_HUGEPAGE);            // 长度必须是 2 MiB 整数倍
   memset(p, 1, N);                          // 必须真的 touch 每个字节
   // 再读 /proc/self/smaps_rollup 的 AnonHugePages:
   ```
   本 VM 实测：`AnonHugePages = 65536 KiB / Rss 67368 KiB` → **100% 落大页，THP 完全可用**。
   （旧结论"THP 从未生效"是错的：之前既没 2 MiB 对齐、也没把长度取整、还可能没 touch。）
3. 在目标程序里判断：`main` 里 dump `/proc/self/smaps_rollup` 的 `AnonHugePages` 与 `Rss` 比值。
   DIV_HEX 修前 = 32768/43580 KiB（只有 3/4），修后大幅提升。

### 9.2 修法（三条，缺一不可）
1. **每个大数组 2 MiB 对齐**：`alignas(1u<<21) static T buf[...]`（原本就有）。
2. **每个大数组的"尺寸"取整到 2 MiB 整数倍**（这是关键，也是之前漏掉的）：
   `madvise` 会按 `[p, p+n)` 切 VMA，`n` 不是 2 MiB 整数倍时尾部那段永远拿不到大页；
   而且相邻对象之间的对齐填充**从来没被 madvise 覆盖过**。
   DIV_HEX 的做法：`L3 = 786432` limb (=6 MiB, 原 600008)、`L10 = 1310720` (=10 MiB, 原 1200016)、
   `INBUF_TOTAL = 22<<20`、`OUTBUF_TOTAL = 12<<20`（原来是 20 MiB+256 / 10 MiB+256）。
3. **别漏对象**：DIV_HEX 原来 `hugify()` 了 13 个数组却漏了 `FMG3`（环形乘法的常驻变换表，热）
   和 `FMG4`（invertappr 的常驻表）。补齐后缺页 1080→443。
4. 注意 `madvise` 长度向上取整可能越过 `.bss` 末尾导致整次调用 `ENOMEM` 而**静默失效**，
   所以推荐"把数组尺寸本身取整"，而不是在 `hugify` 里随意放大长度。

### 9.3 收益参考
DIV_HEX：缺页 1080→443 / 1172→663 / 2240→1218，lri00 −1.9%、lri01 −2.0%、amax02 −3.5%。
MUL_HEX 上同类改动（阵列补齐 2 MiB）缺页 989→209、−1.7%。

---

## 10. FFT 内核换 re/im 分离布局 —— **已实现并证伪**（instructions +3.8%，彻底关掉）

### 10.1 做了什么
按 lead 指定，在 `bf2Fwd` / `bf2Inv` **内部**做局部 re/im 化（不改全局数据结构）：
每次迭代处理 **4 个复数/流**（2 个 interleaved 向量），进入时用 2 条 `vunpcklpd/vunpckhpd`
拆成 4-lane 的 `re`/`im` 两族向量，蝶形全程纯 `vfmadd/vfmsub`（无 shuffle），出口再用 2 条 unpack 合回。
`pointwise` 与其它代码一行未改。生成的 `dh_v5` **28/28 逐字节 AC（一次过）**，说明变换本身是精确的。

### 10.2 实测结果（instructions 确定性指标，3 次取最小）
| case | v4 ins | v5 ins | Δ |
|---|---|---|---|
| length_ratio_integer_00 | 224.3Mi | 232.2Mi | **+3.52%** |
| length_ratio_integer_01 | 240.7Mi | 249.3Mi | **+3.60%** |
| length_ratio_integer_03 | 223.0Mi | 231.7Mi | **+3.90%** |
| length_ratio_integer_04 | 243.1Mi | 253.7Mi | **+4.37%** |
| a_max_b_random_02 | 201.1Mi | 208.0Mi | **+3.38%** |
| 合计 | 1132.2Mi | 1174.9Mi | **+3.77%** |

cycles 同向变差（lri00 91.4M→95.9M）。**按 lead 的判据（instructions 降 ≥5% 才交付）不成立，不交付。**

### 10.3 为什么必然不赚（关键，别再试局部版）
关键是**"局部" re/im 要付两次布局税**，而 interleaved 的广播只付一次：

| | 每 8 个复数的 uop |
|---|---|
| **v4（interleaved + 广播）** | 8 mem + 16 复数乘 + 8 加/减 = **32** |
| **v5（局部 re/im）** | 8 mem + 8 拆分 + 8 复数乘 + 8 加/减 + 8 合回 = **40** |

- interleaved 的 `cmul4` 用 2 条 `vunpck` 把 re / im **各自广播**，一次广播同时喂给
  `rr = re*wr - im*wi` 和 `ri = re*wi + im*wr` 两个结果（靠 `fmaddsub`），
  所以布局税 = **1 条 unpack / 复数**，而且**结果天然还是 interleaved，不需要合回**。
- 局部 re/im 必须 **拆 1 + 合 1 = 2 条 unpack / 复数**，正好把复数乘省下的那 1 条吃掉还有余。
- 净效果：复数乘从 2 uop 降到 1 uop（省 1），但布局从 1 涨到 2（多 1）→ **打平偏亏**，
  再叠加 6 个 `vbroadcastsd` 常量与寄存器压力（v5 的 `bf2Fwd` 栈访问 8→17 次），就是实测的 +3.8%。

### 10.4 唯一可能赚钱的版本（大改，未做）
必须**全局**改成 re/im 分离数组（`split_b2` 直接写 `re[]`/`im[]`、`pointwise*` 改成纯 4-lane 复乘、
`merge_b2` 从 re/im 读回），此时**没有拆分/合回**，布局税 = 0，复数乘 = 1 uop，
理论上 32 → 24 uop / 8 复数（**−25%** 于蝶形，整体约 −7%）。

**实测改动面（2026-12-05 统计 `deliver/DIV_HEX_v4.cpp`，超过 lead 给的 6 函数停手线 → 停手）**：
以 `cpx*` / `double*` 直接访问 FFT 缓冲的函数共 **32 个**，调用点 **140 处**：
- 蝶形叶：`bfPlain, bfFwd, bfInv, bf2Fwd, bf2FwdOne, bf2Inv, bf2InvOne`（7）
- 递归/平坦层：`difFlat, ditFlat, difRec, ditRec, difRecZeroHi, difZeroHiTop`（6）
- 混合 radix 顶层：`dif3StageR, idit3StageR, dif5StageR, idit5StageR`（4）
- 点乘：`pointwise, pointwiseSq, pointwise_blk, pointwise_cross, pointwise_mixed`（5）
- 分裂/合并：`split_b2, split_bal, merge_b2, cyc_fold`（4）
- 调用方：`mul_fft, fm_prep, fm_mul, cyc_prep, cyc_mul_fixed, cyc_mul_var`（6）

### ⚠️ 「阶段 A 不可能绿」——后来者请勿重蹈
任何"分阶段迁移到 re/im"的计划都有一个**逻辑陷阱**：
- **阶段 A**（只改 `split_b2`/`merge_b2` 写/读 re/im，蝶形仍 interleaved，进入时重排）
  只是把数据搬成 re/im，**再加一次重排换回 interleaved**；蝶形的 shuffle 一个都没省，
  所以 **instructions 必然上升**。按"任何阶段 instructions 不降就停"的纪律，**阶段 A 一定会被停掉**。
- 真正有收益的只有 **A+B+C 同时成立**（re/im 数组 + re/im 蝶形 + re/im 点乘），
  **不存在安全的中间绿灯状态**。
- 所以这条线的风险不是"分三步可回退"，而是"**一次性改 32 个函数，所有中间态全亏**"。
  如果将来真要做，正确做法是**编译期双路径**（`#ifdef DH_RI`，默认关闭，`mul_fft` 顶层切换），
  让 interleaved 版原样保留、随时可回退，而不是"分阶段替换"。

**结论：按纪律停手，交付仍是 v4。** 若仍要做，建议单独立项：
用编译期双路径（`#ifdef DH_RI`，默认关闭）把 re/im 版和一维 interleaved 版并存，
只在 `mul_fft` 顶层切换，并以本轮第 12 节的六组稳健性扫描 + 28 点 AC 作为唯一验收门。

## 11. 复现命令

```powershell
$py='C:\Users\Administrator\AppData\Local\Programs\Python\Python311\python.exe'
# 28 点逐字节 AC（脚本内置 cases_dh 全量）
& $py E:\lc_boost\work\dh_fullcheck.py DIV_HEX_v4
# 三个绑定点 cycles/指令/缺页（3 次取最小）
& $py E:\lc_boost\work\dh_bench.py E:\lc_boost\deliver\DIV_HEX_v4.cpp
# 全 28 点矩阵（instructions 为确定性指标）
& $py E:\lc_boost\work\dh_total2.py
# 精度对抗：全 F 输入
& $py E:\lc_boost\work\dh_adv.py
# 精度对抗：balanced 理论最坏输入（每个 digit = 2^(k-1)）
& $py E:\lc_boost\work\dh_worst.py
# 精度余量插桩（系数上界 vs 2^53）
& $py E:\lc_boost\work\dh_margin.py
```
VM 侧单点模板：
```bash
cd /home/azzr/lc && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- \
  ./bin/DIV_HEX_v4 < cases_dh/length_ratio_integer_00.in > /dev/null
```
**测量前必做**：`ps -eo pid,pcpu,comm --sort=-pcpu | head`，确认没有自己之前挂起的死进程
（我被 `timeout` 漏杀的两个进程坑过，整体抬高 ~10%）；并且同一 binary 先跑 12 次看 cycles 极差，
极差 >5% 就只信 instructions。

新增脚本（都在 `E:\lc_boost\work\`）：
`dh_bench.py`（编译+测量）、`dh_lib.py`（实验公共库）、`dh_shape.py`（测试点形状解析）、
`dh_fullcheck.py`（28 点 AC）、`dh_total.py` / `dh_total2.py`（28 点矩阵）、
`dh_adv.py`（全 F 精度压力测试）、`dh_worst.py`（balanced 理论最坏输入）、`dh_margin.py`（精度余量插桩）、
`dh_mk_hybrid.py`（v4 生成器：cyclic-only balanced + cyc_fold + pick_cyclic 判据）、
`bench_ours.cpp`/`bench_aus.cpp`（乘法微基准）、`bench_plan.cpp`（Ausp3x FFT 档位探针）、
`dh_fftcount.py`（两边 FFT 工作量插桩）、`dh_pcyc.py`（pick_cyclic 档位插桩）。

---

## 12. v4 稳健性扫描（与 MUL_HEX 同规格）

**结论：v4 稳健性 OK，六组 × 84 个 case × 三个 binary 逐字节一致。**

参考实现两个（都参与对比，任一不一致即报警）：
`final_v3safe`（CYCB=50，非平衡，已验证）与 `divhex_orig`（在榜原版 `DIV HEX.CPP`）。
脚本 `work/dh_robust.py`（在 VM 上生成输入再逐字节 `md5`/长度/退出码比对），共 **59,224,375 B 输入**。

| 组 | 内容 | case 数 | 结果 |
|---|---|---|---|
| G1 全 F 族 | `F*1066666 / F*533333`、`F*1000000 / 随机400000`、`F*800000 / F*3`、`F*500000 / F*250000`、`F*12000 / 随机7777` | 5 | 全一致 |
| G2 退化 | `0/1`、`0/F*100`、`0/F*1000000`、大数`/1`、`1/2`、等长且 A<B、**前导零**、`F*1600000 / 7` | 8 | 全一致 |
| G3 进位边界 | {`16^k`, `16^k−1`, `16^k+1`} ÷ {`16^m`, `16^m−1`}，三组尺寸 (k,m)=(1000,500)/(100000,100000)/(266666,133333)；另 `1/1`、`16^1200000/2` | 20 | 全一致 |
| G4 符号/零 | 正/正、0/正、正/1、`-`前缀三种组合、`-0` | 7 | 全一致（见下注） |
| G5 极端不平衡 | `1600000/1`、`1600000/800000`、`800000/1600000`（商 0）、`1600000/F*1600000` | 4 | 全一致 |
| G6 dyadic worst | 每个 k-bit digit = `2^(k−1)` 与 `2^(k−1)−1` 两族，k=14..18，4 组尺寸 | 40 | 全一致 |

加上此前已做的：**官方 28 点逐字节 AC**、**管道模式 PIPE_OK**、
`adv.in`（45 query 全 F 族）、`worst.in`（16 query dyadic）。

**注（G4 符号）**：题目域是 `A >= 0, B > 0`，程序解析器不含符号语义；G4 的 `-` 前缀 case
只用于确认 **v4 与参考实现行为完全一致**（都按"跳过非数字字符"处理），不代表支持负数除法。
真正有意义的 G4 子集是 正/正、0/正、正/1、`-0`。

**清理**：`cases_dh/` 已还原为恰好 28 个 `.in` + 28 个 `.out`（对抗输入移到 `rb/`，54 MB），
避免后续 `dh_fullcheck.py` 误把无 `.out` 的对抗文件当官方点。
`work/dh_adv.py` / `dh_worst.py` 已改为从 `rb/` 读写。

---

## 13. 已证伪 / 勿用的实验文件

| 文件 | 结论 | 处置 |
|---|---|---|
| `D:\lc_bench\dh_v5.cpp`（VM `bin/dh_v5`） | **局部 re/im 蝶形：已证伪**，instructions +3.52~4.37%（合计 +3.77%），cycles 同向变差。原因见第 10.3 节的 uop 账 | **勿用**；仅留作证据 |
| `D:\lc_bench\dh_v6.cpp` | **未创建**（全局 re/im 在 scope 核查阶段按纪律停手，见 10.4） | — |
| `deliver/DIV_HEX_v3.cpp` | **有精度 bug**：非平衡 CYCB=51 在 balanced 理论最坏输入（每个 digit = 2^(k-1)）上输出 DIFF；全 F 输入会卡死 | **勿提交**；仅留作对照 |
| `deliver/DIV_HEX_v3_safe.cpp` | 正确（CYCB=50 非平衡），但比 v4 慢（28 点最大 256.65Mi vs 243.10Mi） | 已在榜版本的历史对照 |
| `dh_h50 / dh_h51 / dh_h52`（balanced 全链版） | 全链 balanced（含线性路径）比 v4 的 cyclic-only 慢 0.6~0.9%（线性路径白付布局税） | **勿用**；v4 用的是 cyclic-only |

**当前唯一交付：`deliver/DIV_HEX_v4.cpp`。**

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
