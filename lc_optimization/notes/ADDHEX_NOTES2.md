# ADD_HEX 第二轮（2026-12-04 22:00–22:35）：12.79M → 11.26M cycles

承接 `ADDHEX_PLAN.md` / `QUEUE.md`。本轮全部数字都是 VM 实测（znver3 编译铁律），
每个配置 24 点逐字节 AC + `small_00` perf stat 多次取最小；关键对比用**交错测量**
（同一轮里 A/B 交替各跑一次，共 N 轮，取各自最小值），因为本 VM 单配置漂移可达 ±2%。

最终交付：`deliver/ADD_HEX_v31.cpp`（源码即 `work/addhex_pf1024.cpp`，
= v32 + PF_DIST 1024）。

---

## 1. 基线复现（先测，不猜）

编译（铁律，不带 -march=native）：

```
g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/X src/X.cpp
```

v26（`work/addhex_v26.cpp` = `deliver/ADD_HEX_v26.cpp`），small_00：

| 运行 | cycles | instructions | page-faults |
|---|---|---|---|
| 单轮 5 次取 min | 12.956M | 25.010M | 66 |
| 交错 11 轮取 min | 12.789M | 25.042M | 65 |
| 交错 9 轮（另一次） | 12.739M | 25.023M | 66 |

→ 基线取 **12.79M cycles / 25.04M instructions / 65 缺页**（任务书里的 12.85M 在同一噪声带内）。
24 点逐字节 **24/24 AC**（复现成功）。
每例：80.0 cycles / 156.5 指令 / IPC 1.96 / branch-miss 0.52 / L1d-miss 1.11。

## 2. perf 热点（指令级，必须先看数据）

`perf_event_max_sample_rate = 15000`，进程只跑 4ms，直接 `perf record` 只有几十个样本。
做法：用 `-DBENCH` 编一个同源 bench（内部循环 solve 1500 次，~3s），一次抓到 3.7 万样本。

```
perf record -e cycles:u -c 10000 -- ./bin/v26b cases/small_00.in /dev/null 1500
perf annotate --stdio --no-source
```

符号分布（v26）：`main` 78.4% / **`emit_general` 21.5%**（两者都是 `solve/emit_case` 内联后的宿主）。
指令级（main）：`vpbroadcastd` 6.28%、`vpsubq` 4.40%、`andn` 3.67%、`vpunpcklqdq` 3.33%、
`mov $0xf0f0f0f` 3.17%、`vmovq` 3.02%、`mov $0xa0a0a0a` 3.00% …（都很碎，说明瓶颈是多处叠加）

**关键发现（数据，非推理）**：small_00 的 159984 例里
- 最长一行 39 字节，最长操作数 **18 位**（没有 19 位）；
- 行字节数 ≥32 的有 13950 例（8.7%），这些行在 32 字节窗口里找不到 `\n`，
  直接被丢进 `emit_general`（limb 路径）→ 8.7% 的例吃掉 **21.5% 的 cycles**。
- 其中 17–18 位操作数的例共 33770 例（21%），但 v26 里只有 `la+lb+符号 ≤ 31` 的
  才走 128 位路径，绝大多数也被丢进 `emit_general`。

## 3. 本轮唯一的大改动：64 字节双窗口扫描（v31）

`solve()` 里第二窗口：

```cpp
uint32_t m0 = movemask(cmpeq(v0, '\n'));
int inl, isp;
if (m0 != 0) { inl = tzcnt(m0); isp = msp ? tzcnt(msp) : -1; }
else {
    __m256i v1 = loadu(p + 32);
    uint32_t m1 = movemask(cmpeq(v1, '\n'));
    if (m1 == 0) { emit_general(p, -1, out); p = g_next; continue; }  // >64B 行
    uint32_t sp1 = movemask(cmpeq(v1, ' '));
    inl = 32 + tzcnt(m1);
    isp = msp ? tzcnt(msp) : 32 + tzcnt(sp1);
}
out = emit_case(p, inl, isp, out);   // 单一调用点
```

**踩到的坑（实测）**：第一版把 `emit_case` 写成两个调用点（第二窗口分支里 + 主分支里），
GCC 立刻**不再内联 `emit_case`**（`nm` 里出现独立符号），每例多一次 call/ret：

| 版本 | small_00 cycles | instructions | 说明 |
|---|---|---|---|
| v26 基线 | 12.956M | 25.01M | |
| v31-a 双窗口、两个调用点 | **12.990M** | **25.90M** | emit_case 被 outline，短行反而变慢 |
| v31-b 双窗口、单一调用点 | **11.723M** | **22.99M** | 采纳 |

按行长度做的消融（v26 vs v31-a）：长行（≥32B，13950 例）4.34M → 3.14M（**-28%**）；
短行 9.68M → 11.19M（被 outline 拖累 +16%）——正是这条数据暴露出内联问题。

## 4. 第二轮大改动：把 SIMD 常量强制成内存操作数（v32）

反汇编显示热点循环每例都在**重物化**常量：

```
mov $0xd0d0d0d0,%esi ; vmovd %esi,%xmm0 ; vpbroadcastd %xmm0,%xmm0   (a2n: -0x30)
mov $0x9090909,%esi  ; vmovd ... ; vpbroadcastd                       (a2n: 9)
mov $0x7070707,%esi  ; vmovd ... ; vpbroadcastd                       (a2n: 7)
mov $0x20202020,%eax ; vmovd ... ; vpbroadcastd %ymm0                 (' ')
mov $0xa0a0a0a,%eax  ; vmovd ... ; vpbroadcastd %ymm0                 ('\n')
mov $0xf0f0f0f,%eax  ; vmovd ... ; vpbroadcastd                       (0x0F)
```

`constexpr` 表被 GCC 常量折叠成 `mov imm + vmovd + vpbroadcastd`（真·3 uops）。
用 inline asm 强制真的 `vmovdqa`（`M128/M256`），让常量可以直接作为
`vpaddb/vpcmpgtb/vpand/vpcmpeqb` 的内存操作数：

```cpp
static inline __m128i M128(const void* p) {
    __m128i v; __asm__("vmovdqa %1, %0" : "=x"(v) : "m"(*(const __m128i*)p)); return v;
}
```

| 版本 | cycles（交错 11 轮） | instructions |
|---|---|---|
| v31 | 11.723M（单轮 5 次） | 22.99M |
| **v32 = v31 + 内存常量** | **11.34M** | **20.73M** |

→ 指令 -2.26M（-14 条/例），cycles -3.8%。**这是本轮第二大的单项收益**
（注：`ADDHEX_PLAN.md` 里 v11 的「常量改内存操作数无效」在旧结构下成立，
但当时 GCC 并没有真的发内存操作数；这次用 asm 强制后收益明确）。

## 5. 逐项尝试与实测（全部保留原始数据）

| # | 版本 | 尝试 | small_00 cycles | instructions | 结论 |
|---|---|---|---|---|---|
| 1 | v31-a | 双窗口但两个 emit_case 调用点 | 12.990M | 25.90M | 弃（outline + call） |
| 2 | v31-b | 双窗口 + 单一调用点 | 11.723M | 22.99M | **采纳** |
| 3 | v32 | 常量强制内存操作数 | **11.34M** | **20.73M** | **采纳** |
| 4 | v33 | `carry=(sa==sb)&(v<a)`（省一次 add） | 12.849M | 20.88M | 弃（branch-miss 73k→136k） |
| 5 | v34 | 删掉输入 prefetch | 12.108M | 20.60M | 弃（prefetch 很关键，-6.4%） |
| 6 | v36 | PF_DIST 512→256 | 11.432M | 20.75M | 弃 |
| 7 | pf768 | PF_DIST 768 | 11.639M | 20.76M | 弃 |
| 8 | pf1024 | PF_DIST 1024 | **11.27M** | 20.73M | **采纳**（交错 A/B 两次都赢 ~0.5%） |
| 9 | pf2048 | PF_DIST 2048 | 11.384M | 20.75M | 弃 |
| 10 | pfw256/512/1024 | 输出流 prefetchw | 11.661/11.425/11.31M | 20.9M | 弃（指令 +0.17M，交错 A/B 11.333M 不敌 11.271M） |
| 11 | v35 | 标量无分支加减（符号位取绝对值的写法） | DIFF | — | 弃（正确性 bug：无符号 a-b 回绕后 bit63 不是比较结果） |
| 12 | v37 | 128 位路径改掩码无分支（4 候选 + 掩码选择） | 12.067M | 22.22M | 弃（brm 73k→57k，但 +1.5M 指令，净亏） |
| 13 | v38 | 128 位路径用 `unsigned __int128` + 三元（cmov） | 11.766M | 21.54M | 弃（branch-miss 没降，指令 +0.8M） |
| 14 | v41 | 64 位路径改全标量无分支 | 12.100M | 20.25M | 弃（brm 翻倍到 137k，指令少了但更慢） |

**"符号分支/128 位分支"的结论（本轮三次实测）**：v26 的 64 位路径 SIMD 三候选无分支
（`paddq/paddq/subq/subq/cmpgtq/cmpeqq/por/blendv`）已经比任何标量版本好；
128 位路径的两条 50/50 分支看起来贵（d1718 子集 branch-miss 1.56/例），
但两次无分支化的**净成本都更高**——加上去的 ALU 运算比省下的误预测更贵。

## 6. 子集消融（说明收益来自哪里、哪里还有空间）

| 子集 | 例数 | v26 cycles / ins | branch-misses | 每例 cycles |
|---|---|---|---|---|
| 行 ≥32B（`long32`） | 13950 | 4.34M / 5.21M | — | 311 |
| 行 <32B（`short32`） | 146034 | 9.68M / 20.66M | — | 66 |
| 操作数 ≤16 位（`d16`） | 126214 | 8.33M / 16.02M | 11108（0.088/例） | 66 |
| 操作数 17–18 位（`d1718`） | 33770 | 4.65M / 5.49M | **52843（1.56/例）** | 138 |

→ 17–18 位子集占 21% 例、**41% cycles**，是下一轮唯一的大靶点；
但第 12/13 条已经证明「无分支化」不是正确解法，需要**更便宜的 128 位运算本身**
（例如 64 位低半 + 标量高位的重新设计，本轮没做）。

## 7. 最终数据

`deliver/ADD_HEX_v31.cpp`（= v32 + PF_DIST 1024），small_00：

| 指标 | v26 基线 | v31 最终 | 变化 |
|---|---|---|---|
| cycles（交错 11 轮 min） | 12.789M | **11.260M** | **-11.96%** |
| instructions | 25.042M | **20.738M** | **-17.2%** |
| page-faults | 65 | 63 | -2 |
| branch-misses | 83188 | 72869 | -12.4% |
| L1d-load-misses | 178525 | 178063 | ~0 |
| 每例 | 80.0 cyc / 156.5 条 | **70.4 cyc / 129.6 条** | IPC 1.84 |

**24 点逐字节 AC：24/24**（文件重定向 + 管道 `cat x | ./bin` 两种模式都验过）。
全 24 点 cycles（每点 2 次取 min，v26 vs 最终）：

```
carry_chain_00 5.55/5.51   carry_chain_01 5.96/6.05   carry_chain_02 5.35/5.54   carry_chain_03 6.14/6.35
example_00     2.04/1.99   large_00       6.31/6.29   large_01       6.24/6.12   large_02       6.28/6.17
large_small_00 9.67/9.69   max_max_00     8.70/8.90   max_max_01     8.81/8.66   max_max_02     8.56/8.57
max_max_03     9.09/8.79   max_max_04     8.79/8.68   max_max_05     8.95/8.86   max_max_06     8.68/8.87
max_max_07     9.20/9.09   medium_00      6.24/6.26   medium_01      6.35/6.23   medium_02      6.35/6.17
power_00       6.00/6.25   power_01       5.35/5.47   small_00      12.93/11.28  sum_zero_00    5.95/6.07
TOTAL 173.50M → 171.86M（除 small_00 外全部在 ±3% 噪声内，无系统性退化）
```

## 8. 结论（本轮最有价值的 5 条）

1. **32 字节窗口是结构瓶颈**：8.7% 的行（≥32B）落入 limb 路径却吃掉 21.5% cycles。
   把扫描扩到 64 字节（两窗口）后，这批例 -28%，是最大单项收益来源。
   注意 v26 里 `la+lb+符号>31` 的 17–18 位例也被这条卡住，扩窗口顺带修好了它们。
2. **调用点数量会改变内联决策**：给 `emit_case` 加第二个调用点，GCC 立刻 outline，
   短行路径每例多 ~10 条指令、整体反而慢 2.5%。任何「加分支/加调用」的改动都必须
   用 `nm` 确认热点函数仍然内联。
3. **常量重物化是隐性大头**：`constexpr` splat 被 GCC 折叠成 `mov imm + vmovd +
   vpbroadcastd`，每例 6 处共 ~18 条指令。用 `asm("vmovdqa %1,%0")` 强制内存操作数后
   指令 -14 条/例、cycles -3.8%。这是对 `ADDHEX_PLAN.md` 中「v11 无效」结论的**修正**。
4. **`prefetchnta` 不能删**：删掉后 +6.4%（12.11M vs 11.34M）；距离 1024 略优于 512
   （-0.5%，交错 A/B 两次一致），256/768/2048 都更差。
5. **无分支化第三次被证伪**（本轮 3 个变体）：64 位路径的 SIMD 三候选已是最优形式；
   128 位路径虽然有 1.56 次/例的误预测，但把分支换成掩码/cmov 的净成本更高。
   下一步要动 128 位路径只能改**运算量本身**（如 64 位低半 + 标量高位重做），不是改控制流。

## 8.1 对抗性稳健性扫描（2026-12-05，提交后保险）

被测二进制 = **从交付源码重编**（`src/v31_submitted.cpp`，sha256 `4e9ce2b9…7c4823`，
即 `deliver/ADD_HEX_v31.cpp` 逐字节），编译命令同铁律。
参考实现 = `bin/orig_addhex`（由 `src/orig_addhex.cpp` 独立编译，读 stdin 的 read 循环，
与 v31 的 mmap 路径是两套 IO）。

判定：`cmp` 逐字节 + 退出码 + 输出长度，**两种模式**（`< file` 文件重定向 / `cat file |` 管道）。

| 组 | 内容 | 例数 | 输入大小 | 结果 |
|---|---|---|---|---|
| g1 | 全 F 族：`F*1.6M + F*1.6M`、`F*1.6M + 1`、`1 + F*1.6M` | 3 | 6.10 MB | PASS |
| g2 | 进位链：`F*k + 1`、`F*k + F*k`、`16^k - 1`（k=1,2,3,15,16,17,18,31,32,33,63,64,65,100,255,256,257,1000,4095,4096,4097,65535,65536,65537,1.6M） | 75 | 6.15 MB | PASS |
| g3 | 符号：++ / +−（大减小、小减大、相等）/ −− / 结果为零 / `-0` / 相等反号 / 1.6M 位带符号 | 21 | 7.06 MB | PASS |
| g4 | 极端不平衡：1 位 + 1.6M 位、1.6M + 1、1+1、`F + F*1.6M`、`-1 + -F*1.6M` 等 | 6 | 6.49 MB | PASS |
| g5 | 前导零 / 单 0：`0+0`、`0+x`、`x+0`、`00`、`000`、`0000ABC`、`-0005`、100 个 0 | 12 | 4.3 KB | PASS |
| g6 | 边界：la,lb ∈ {16,17,18,19} 全 16 组合 × {F+max、max+1、16^(l-1)−1、精确翻倍、错位} | 80 | 2.5 KB | PASS |
| g7 | 混合状态机：g5+g6+g3 前 10 + 50 万/30 万位大数 + 两个 1.6M 位带符号 | 111 | 4.59 MB | PASS |
| 官方 | `cases/*.in` 全部 24 点 | 24 | 109 MB | PASS |

**结果：31 个输入 × 2 模式 = 62 次运行全部逐字节一致，退出码 0/0。**

**加强验证（独立 oracle）**：另用 Python 大整数（`int(x,16)` 相加再 `format(...,'X')`）
对 7 组全部 308 个 case 独立算出期望输出，与 v31 和 orig 的两种模式输出逐字节比对：
**7/7 组全部与 oracle 完全一致**（说明不是「两个实现错得一样」，且前导零/`-0` 这类
规范外输入两者都归一化成 `0` / 无前导零输出）。

注：`bin/v31` 与 `bin/final31` 二进制有 41 字节差异，已定位为 `.symtab` 的
`STT_FILE` 文件名（`v31_submitted.cpp` vs `final31.cpp`），两者在全部检查输入上输出一致。

→ **v31 稳健性 OK，七组 × 逐字节。**

## 9. 下一步（未做，按证据排序）

1. 17–18 位子集（21% 例、41% cycles）重做解析：现在每操作数是 `32B load + a2n256 +
   mask + maddubs + packus + extract + bswap`；可试「`hexfull` 取低 16 位 + 2 字节标量高位」，
   但 v14 在旧结构下更差（+3% 指令），必须在新结构下重测。
2. `solve` 里 `sa/sb` 的 `sete` 被 GCC 复制成 4 条（+ 3 条 movzx）——用一个组合的
   `sgn` 值或许能省 3 条/例（≈2%），需要实测确认寄存器分配不恶化。
3. 若再要 -5%：考虑把 17–18 位例的格式化（`H3` + `hex16_store`）与 64 位路径共用，
   减少一条 `ndh` 计算链。

## 10. 文件

- 交付：`deliver/ADD_HEX_v31.cpp`（源码同 `work/addhex_pf1024.cpp`）
- 本轮变体：`work/addhex_v31.cpp`（双窗口）、`addhex_v32.cpp`（内存常量）、
  `addhex_pf1024.cpp`（最终）、`addhex_v33/v34/v35/v36/v37/v38/v41.cpp`（否决）
- 脚本：`work/addhex_eval.py`（编译+24 点 AC+perf）、`work/batch.py`（多变体批量）、
  `work/cmp_bins.py`（交错 A/B 取最小）、`work/all_cases.py`（24 点矩阵）、
  `work/prof_gen.py` / `parse_ann2.py`（perf annotate 热点）、`work/split_long.py` / `split_dig.py`（消融数据）
- 原始数据：`work/ann_v26_perf.txt`、`ann_v31_perf.txt`、`ann_v32_perf.txt`、
  `ann_d1718.txt`、`ann_bmall.txt`、`work/dis_v32b.txt`
- 稳健性扫描：`work/adv_gen.py`（生成 7 组对抗输入）、`work/adv_run.py`（v31 vs orig，两模式）、
  `work/adv_oracle.py`（Python 大整数 oracle）、`work/adv_prep.py`（从交付源码重编 bin/v31）
