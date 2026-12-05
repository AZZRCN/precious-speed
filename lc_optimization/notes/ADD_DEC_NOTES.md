# ADD_DEC：把 ADD_HEX v31 架构移植到十进制（2026-12-05）

基线 = `E:\precious_speed\BEST_20260913\ADD.CPP` 用铁律 flags 重编
（`g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3`），VM `cases_ad` 22 点。
交付 = `deliver/ADD_DEC_v2.cpp`（= `work/adddec_pf1024.cpp`）。

## 0. 基线纠正（实测）
| 编译方式 | small_00 cycles | instructions | branch-miss |
|---|---|---|---|
| **铁律 flags（znver3）** | **26.25M / 26.50M / 26.52M / 26.91M** | 46.5M | 86.3k |
| 去掉 -march（= VM 上旧的 `bin/adddec_orig` 编法） | 30.92M | 47.11M | 97.0k |
| `-march=native`（本机 Intel，不代表判题机） | 26.64M | 45.9M | 86.1k |

→ 任务书里的 34.31M 不可复现（旧二进制 + 会话噪声）。确认基线取 **26.5M（131.5 cyc/例）**。

## 1. ADD.CPP 的结构 vs ADD_HEX v31（差异）
| 维度 | ADD_HEX v31 | ADD.CPP（改前） |
|---|---|---|
| 扫描 | 每行 1×32B load + 2 cmp + 2 movemask → 两个 token 长度全免费；>32B 走第二窗口 | 每 token 2×16B load + 2×digitMask16 + ctz；一行 4 load / 4 mask / 2 ctz |
| 解析 | 16B + 掩码 + maddubs + packus + bswap ×2 | pshufb 右对齐 + maddubs/madd/packus/madd + 2×extract + imul 1e8；**parseSIMD 未被内联**（独立符号 17.5%，每 token 一次 call） |
| 快路径判据 | la,lb ≤16（64 位）/ 17-18（128 位）/ 其余 general | `dla<=18 && dlb<=18` |
| 格式化 | lzcnt→d→变长移位→pshufb→一次 16B store | 4 次除（/1e8, /1e8, /1e4×2）→ 5×4B 表项存栈 scratch → 32B 整块 memcpy |
| 常量 | asm 强制内存操作数 | `constexpr` splat 被折叠成 mov+vmovd+vpbroadcastd（每 token 4 组） |
| 预取 | prefetchnta p+1024 | 无 |
| 输入 | mmap + 128B prologue | mmap 无 prologue，全部带 iEnd 边界检查 |

## 2. v2 改了什么
1. **双窗口扫描**（`\n`/`' '` 两个掩码一次拿长度，>32B 用第二窗口，>64B 回原 `adSlowLine`）。
   保持 **单一 `emit_case`/`writeI64Fast` 调用点**（HEX 上踩过 outline 的坑）。
2. **解析内联**：`decParse16(end,len)` = 16B load + `-0x30` + **尾部 L 字节掩码**（`AD_ENDMASK`，
   注意不是 `kShufRight`：这里按 token 末尾对齐加载）+ maddubs/madd/packus/madd + imul 1e8。
   17~18 位走 `decParse18`（低 16 位 SIMD + 1-2 位标量）。
3. **常量强制内存操作数** `asm("vmovdqa %1,%0")`（HEX 实测 -3.8% 的做法）。
4. **输入 mmap 加 1 页 prologue/epilogue**：允许 token 前 16B / 输入末尾 64B 的安全越界读。
5. `prefetchnta p+1024`（DEC 上重扫：0/256/512/1024/2048 = 21.53/21.63/21.53/**21.10**/21.77M）。
6. `MAP_POPULATE`（缺页 209 → 142）。
7. 格式化保留 scratch 方案，但 **99.87% 的例跳过第 4 次除法**（结果 <1e16 ⇒ q2=0）。

## 3. 成本分解（探针实测，200k 例）
| 版本 | cycles | instructions | 含义 |
|---|---|---|---|
| 完整 v2 | 21.0–21.2M | 37.6M | 105 cyc/例 |
| `pnofmt`（只留 scan+parse+add+decDigits） | 14.29M | 28.18M | 格式 = **6.7M（33 cyc/例）** |
| `pscan`（scan+add+decDigits，parse 用常量） | 11.09M | 19.13M | parse = **3.4M**；scan+loop = **11.1M（55 cyc/例）** |

→ 剩余大头是 scan/loop（长度+符号+decDigits+游标），不是解析也不是格式化。

## 4. 否决清单（都有实测）
| 变体 | 尝试 | cycles | ins | 结论 |
|---|---|---|---|---|
| v3 | 解析常量提到循环外 + 跳过 q2 查表 | 21.36M | **34.19M** | 指令 -3.4M 但更慢（寄存器压力），弃 |
| v4 | 2 位数字表（200B，全 L1） | 25.05M | 49.41M | L1 miss 364k→241k，但指令 +12M，弃 |
| v5 | 表驱动 SIMD 变长移位（去掉 scratch/32B 拷贝） | 21.91M | 40.27M | 拷贝的 store-forward 不是瓶颈，弃 |
| v6 | 输入/输出游标改局部变量（去全局 load/store） | 21.45M | 38.20M | 噪声内无收益，弃 |
| — | `pnocopy`/`pbytedst` | — | — | 证明瓶颈不是 32B 拷贝（编译器把死代码删了/字节版更慢） |

## 5. 最终数据
| 指标 | ADD.CPP 基线 | **ADD_DEC_v2** | 变化 |
|---|---|---|---|
| small_00 cycles（交错 9 轮 min） | 26.522M | **21.186M**（单次最好 21.014M） | **-20.1% ~ -20.8%** |
| instructions | 46.516M | **37.623M** | **-19.1%** |
| page-faults | 209 | 142 | -32% |
| branch-misses | 86.3k | 102.3k | +18%（见下） |
| L1d-load-misses | 383.8k | 365.1k | -5% |
| 每例 | 132.6 cyc | **105.9 cyc**（最好 105.1） | |

仍高于 HEX 的 70.6 cyc/例（1.5×），差距主要在 scan/loop（55 cyc）与十进制格式化的除法链。

## 6. 验收（全过）
- **22/22 点逐字节 AC**（文件重定向 + `cat |` 管道两种模式）。
- **七组对抗**（全 9 族 / 进位链 / 符号 / 极端不平衡 / 前导零 / 16-20 位边界 / 混合 T）
  × 二进制与 `bin/adddec_orig` × 文件/管道 = **116 次运行，0 不一致**。
- **独立 Python 大整数 oracle**（`int()` 相加，`sys.set_int_max_str_digits(0)`）逐字节比对：
  7 组全部一致（含 100 万位、前导零、`-0`）。

## 6.5 第二轮：拆 scan+loop 55 cyc（2026-12-05 晚）
### 分段实测（探针都基于 pscan = scan+add+decDigits，11.09M / 55.5 cyc/例）
| 探针 | cycles | Δ | 结论 |
|---|---|---|---|
| p1 去掉 `decDigits` | 10.74M | **−0.36M = −1.8 cyc/例** | d 的计算在关键路径之外，不值得动 |
| p3 去掉 `prefetchnta` | 12.51M | **+1.42M = +7.1 cyc/例** | 预取很关键（1024 保持） |
| p4 指针按常数推进（断开 inl 依赖） | 10.41M | **−0.68M = −3.4 cyc/例** | 指针推进链 3.4 cyc；同时 L1 miss 0.63→0.28/例 |
| p2 去掉符号判断 | 13.81M | +2.7M | **无效探针**（改变了分支分布），仅记录 |

→ 55.5 cyc 的构成：decDigits 1.8 + 指针链 3.4 + 预取（不加则 +7.1）+ 其余 ≈43 cyc
  = **72–95 条指令的吞吐（IPC≈1.7）+ 输入流 L1 miss（~0.6/例）**。
  **没有单一算术块占大头**，所以微优化只能拿到 1–2%，这也是本轮四次尝试都只有小收益的原因。

### 采纳：v3（= `work/adddec_v7.cpp`）
1. **符号熔进扫描掩码**：`vpcmpeqb('-')` + `vpmovmskb` → `nega = mneg&1`、`negb = (mneg>>(isp+1))&1`，
   去掉 2 个 `cmpb`+2 个 `sete`+2 个 `movzbl`。
2. **两个 token 合并成一条 256-bit 解析链** `decParse2`：lane0=tokenA、lane1=tokenB，
   共用一套 `sub/and/maddubs/madd/packus/madd`，常量 4 次加载/例（原来 8 次），
   token 窗口用 `vinserti128` 直接带内存操作数。
   `len>16`（21% 的行）走原来的双 `decParse16/18`，一条分支取代原来的两条。

### 否决（本轮实测）
| 变体 | 尝试 | cycles | ins | 结论 |
|---|---|---|---|---|
| v8 | 把两处长度范围检查合并成一条 `ulen` | **28.56M** | 51.87M | GCC 代码生成爆炸（+15M 指令），弃 |
| v9 | VNL/VSP 用普通 `_mm256_set1_epi8` | 20.88M | 38.17M | 常量又被重物化，弃 |
| v7pf512/2048 | 预取距离 | 21.15M / 21.56M | — | 1024（20.79M）仍最优 |

### v3 最终数据
| 指标 | ADD.CPP 基线 | v2 | **v3** |
|---|---|---|---|
| cycles（交错 9 轮 min） | 26.82M（同会话） | 21.18M | **20.79M** |
| instructions | 46.52M | 37.62M | **36.39M** |
| 每例 cycles | 134.1 | 105.9 | **103.9** |
| 相对基线 | — | −20.1% | **−22.5%** |
| branch-misses | 86.2k | 102.6k | 147.9k（合并解析那条 21% 分支） |

**验收**：22/22 AC（两种模式）+ 七组对抗 116 次运行 + Python oracle **全过**
（用 `bin/v3` 重跑了一遍 advd_run，BINS=[v3, adddec_orig]）。

## 6.6 第三轮：两例一批 + 17-18 无分支（→ v4）
### 两例一批（64B 窗口找两个换行）
设计：一次 load v0/v1（64B），同时算 `\n`/`' '`/`'-'` 三组掩码；
`inl1 = tzcnt(nm)`、`rest = nm & (~0ULL << (inl1+1))`、`inl2 = tzcnt(rest)`，
两例分别用 `mn` 和 `mn>>(inl1+1)` 取符号位；两例合并写。
**outline 陷阱实测（`nm -C bin/X | grep -iE 'emit|writeI64|decParse'`）**：

| 版本 | 热点函数状态 | cycles | instructions |
|---|---|---|---|
| v10 首版（三个 always_inline 副本，但 `writeI64Fast`/`decParse2` 被 outline） | 4 个独立符号 | **22.09M** | 44.07M |
| **v11 = v10 + 对 `writeI64Fast`/`decParse2` 也加 always_inline** | 只剩 decParse16/18（冷路径） | **20.00–20.46M** | 38.07M |

→ 仅仅把两个被 outline 的 helper 强制内联，就把"两例一批"从 **+6.2% 变成 −3~4%**。
  这条再次验证：**加调用点必须 `nm` 复核**，而且 GCC 会顺手把 helper 也 outline。

### 17-18 位无分支（v12 = v11 + 该改动）
把 `(diga|digb)<=16` 的分支换成：`decParse2` 用 `min(len,16)` 掩码 + 标量高位补偿
（`hi = a0*10+a1`（len=18）或 `a0`，再 `&- (len>16)`），全程 cmov/掩码。
- branch-misses：149k → **70k**（−0.4/例 ≈ −1.3M cycles）
- instructions：38.07M → 41.36M（+16 条/例 ≈ +1.3M cycles）
- **净效果：−0.5% ~ −2.8%（分会话），两个方向基本抵消**；保留 v12 是因为它平均更快、
  且 brm 只有一半（对判题机预测器更稳）。

### 最终（v4 = `work/adddec_v12.cpp`）
| 指标 | 基线（同会话） | v3 | **v4** |
|---|---|---|---|
| cycles（交错 9 轮 min） | 26.542M | 20.79M | **19.87M**（单次最好 19.46M） |
| instructions | 46.486M | 36.39M | 41.36M |
| page-faults | 209 | 142 | 143 |
| branch-misses | 85.9k | 147.8k | **70.5k** |
| 每例 cycles | 132.7 | 103.9 | **97.3–99.3** |
| 相对基线 | — | −22.5% | **−25.1% ~ −26.7%** |

**验收**：22/22 AC（文件 + 管道两种模式，从交付源码 `deliver/ADD_DEC_v4.cpp` 重编）+
七组对抗 × {v12b, adddec_orig} × 两种模式 + Python oracle = **116 次运行 0 不一致**。

## 6.7 第四轮：砍掉 libstdc++ 运行时（→ v5，−9.9%）
### 先量启动成本（`printf '0\n' | perf stat -e cycles`，T=0 空跑）
| 程序 | startup cycles | ldd 库数 |
|---|---|---|
| 空 main（`int main(){}`） | **1.14M** | 3（只有 libc） |
| `#include <iostream>` + 空 main | **3.13M** | 6 |
| `#include <vector>` + 一次 resize | **3.05M** | 6 |
| **v4final** | **3.20–3.30M** | 6 |
| → **v5** | **1.27M** | **3** |

→ **libstdc++ 的光加载就值 ~1.9M cycles**（对 19.9M 的题 = **9.6%**），与 MUL_HEX 的结论一致。

### v4 依赖 libstdc++ 的根源（`nm -u | grep -E 'GLIBCXX|CXXABI'`）
```
U __cxa_allocate_exception / __cxa_throw / __gxx_personality_v0   (EH)
U _Znwm / _ZdlPvm                                                 (operator new/delete)
U _ZNSt9bad_allocD1Ev / _ZSt20__throw_length_errorPKc             (vector)
U _ZSt21ios_base_library_initv                                    (<iostream> 的静态初始化)
```
### 做的四件事
1. **`std::vector<T>` → `AdVec<T,Alloc>`**（malloc/realloc 实现，19 处全部替换；`AlignedAlloc32` 的
   `throw bad_alloc` 改 `abort`）。算术路径一行没动。
2. **`#include <iostream>` 删除**（改 `<iosfwd>`），删掉两个只用于调试的 `print()` 和两个
   `operator<<</>>`（都无引用）。
3. **删掉 `_hint_export_*` volatile 钩子 + `fib_table[]` + `fib1/fib2`**：这些"导出钩子"会
   **强制实例化整个 FFT/除法死代码**（`nm` 里曾有 fftMul/fftSqr/fib1/fib2，二进制 196KB），
   并且 `static const Integer fib_table[]` 就是那**唯一的全局构造器**。删掉后二进制 196KB → **137KB**。
4. **把 `hint::Integer a, b;` 从 main 的局部变量改成文件作用域 static**：
   这是最后 1.9M 的关键——main 里只要有"带析构的局部对象 + 可能抛异常的调用"就会生成
   EH landing pad → 引用 `__gxx_personality_v0` → libstdc++ 重新被 NEEDED。
   移出后 main 没有局部析构对象，personality 消失，`ldd` 只剩 libc。
   **注意反向实验**：给函数加 `noexcept` 反而更差（noexcept 会生成 terminate landing pad，
   又把 personality 拉回来，实测 slim7 = 3.22M，维持 6 库）。

### 结果
| 指标 | v4 | **v5** | 变化 |
|---|---|---|---|
| small_00 cycles（9 轮交错 min） | 19.87M | **17.90M** | **−9.9%** |
| instructions | 41.35M | 39.85M | −3.6% |
| page-faults | 142 | **64** | −55% |
| branch-misses | 70.6k | 61.5k | −13% |
| 每例 cycles | 99.4 | **89.5** | |
| 相对基线（26.54M） | −25.1% | **−32.5%** | |
| 依赖库 | 6（libstdc++/libm/libgcc_s） | **3（仅 libc）** | |
| 二进制 | 196KB | **137KB** | |

**全 22 点矩阵**（v4 → v5，每点 2 次取 min）：所有点都快了，**TOTAL 346.81M → 281.45M（−18.9%）**；
`max_max_*`（200 万位大数）19.4M → 13.8M，缺页 877 → 553，**大数路径没有退化反而更快**。
**验收**：22/22 AC（文件 + 管道）+ 七组对抗 116 次运行 + Python oracle 全过
（用 `bin/v5` 重跑）。

## 6.8 第五轮：格式化与 scan 的进一步尝试（判据 ≤15.2M，未达成 → v5 保持）
判据：17.90M → ≤15.2M（−15%，judge 6ms→5ms）。**本轮全部实测如下，没有一项达到 15%**。

### 先量当前分块（v5 上的探针）
| 版本 | cycles | instructions | 含义 |
|---|---|---|---|
| v5final | 17.66–17.96M | 39.85M | 89.5 cyc/例 |
| 去掉格式化（只留 d + 推进游标） | **11.65M** | 30.89M | **格式化 = 6.0M（30 cyc/例，45 条/例）** |

### 逐项试过（每项单独编译 + 测量）
| 变体 | 内容 | cycles | 结论 |
|---|---|---|---|
| s6div | 除法重结合（`a=uv/1e4`、`b=uv/1e8` 并行，缩短依赖链） | 17.60 / **18.04**（两次） | 噪声内、长跑更差 → 弃 |
| s6small | **把 40KB 表压到 4KB 足迹**（`t[g & 1023]`，输出故意错，纯计时） | 17.90 vs 17.96 | **L1 miss 327k→204k，cycles 不变** → **表的 L1 miss 不是瓶颈**（OOO 完全盖住） |
| s6cp16 | 32B 拷贝改 16B（纯计时） | 17.81 vs 17.77 | 拷贝宽度无关 → store-forward 也不是瓶颈 |
| s6sign | 符号判断从 SIMD `'-'` 掩码改回 2×`cmpb` | **20.12M（+13%）** | SIMD 掩码必须保留 |
| s6pf512 / s6pf2048 | 预取距离 | 17.71 / 18.33 | 512≈1024 最优，2048 差 |

### 对任务书三条建议的实测回答
1. **「4 次除法降到 2 次」**：当前**公共路径其实只有 3 次**（`uv/1e8`；`q1>=1e8` 的第 4 次在 99.87% 的例里被跳过）。
   而"2 次除法"的前提是 **和 <10^10**，本题 small_00 的结果位数分布实测：
   ≤10 位只占 **30.8%**，11–19 位占 **69.2%**（18 位 21520 例、19 位 261 例）。所以该方案只覆盖三成，
   加上分支会得不偿失。**9 位一组的 1e9 拆分**、**1e16 拆分**也都算过：除法次数 ≥3，无收益。
2. **「decDigits 从位数推」**：decDigits 实测只有 **1.8 cyc/例**（p1 探针），省掉它最多 −1.8 cyc。
   而且只有同号加法能这么推（异号差的位数与 la/lb 无关），加分支反而更贵。
3. **「scan+loop 再压」**：v4 已经两例一批；本轮预取/符号/除法重结合都试过，没有可再压的点。

### 结论
格式化 30 cyc 的构成被三条探针同时否定（表 miss、拷贝宽度、除法延迟都不是瓶颈），
剩下的是 **~45 条指令在一条长依赖链上的纯吞吐（IPC≈1.5）**。
要达到 −15% 必须换算法（全 SIMD 无表十进制转换），那是重写级改动、收益不确定，本轮不做。
**v5 保持为 ADD_DEC 终版：17.7–17.9M / 每例 89.5 cyc / judge 6ms / 相对基线 −32.5%。**

## 6.9 格式化的有限差分（收尾实验，2026-12-05）
方法：从"无格式化"基线（只留 abs + decDigits + 游标推进）出发，**逐段加回**并计时
（输出故意错，纯计时；每段用 `asm volatile("" :: "r"(...))` 防止死代码消除）。

| 版本 | 内容 | cycles | 增量 |
|---|---|---|---|
| fd0 | 无格式化（基线） | 11.736M | — |
| fd1 | + 除法与 5 个 4 位组（`uv/1e8`、`%1e8`、`/1e4`²） | **15.585M** | **+3.85M = 19.2 cyc/例（65%）** |
| fd2 | + 5 次 4 位查表（40KB 表） | 16.744M | +1.16M = 5.8 cyc/例（19%） |
| v5 | + 20B 拼装 + 32B 拷贝 + 换行 | 17.684M | +0.94M = 4.7 cyc/例（16%） |

**结论：除法段独占 19.2 cyc，正等于它的串行依赖链长度**
（`mulx`5 + `shr`1 + `imul`3 + `sub`1 + `imul`3 + `shr`1 + `imul`3 + `sub`1 ≈ 18），
不是吞吐、不是 miss。针对它做了两种重写，都实测否决：

| 重写 | 内容 | cycles |
|---|---|---|
| s6div | 分解决策改为 `a=uv/1e4`、`b=uv/1e8` 并行（链 18→14） | 17.60 / 18.04（两次）→ 中性 |
| s6vmul | 两次 `/1e4` 合成一条 `vpmuludq`（你建议的定点乘） | **18.58（+3.8%）**，SIMD 乘延迟 5 > imul 3 |

→ 5 个十进制组从 64 位值里出来，**至少要 2 次串行除法**（1e8 与 1e4 都不是 2 的幂），
18-cycle 的链是结构性的；再压只能换"完全无 64 位除法"的算法（如分 16 位 limb 做十进制转换），
收益不确定且是重写级改动。**故按判据收尾：v5 封盘。**

## 7. 下一步（按证据）
1. 每例已到 97–99 cyc（目标线 95）。剩余：格式化 33 cyc（4 除法 + 5 次 40KB 表查，
   ~1 L1 miss/例）与 scan 的纯吞吐；两者都已被探针证明"没有单点浪费"。
2. 若不满足，可再试：把两例的 `writeI64Fast` 也流水化（先算两例的 value，再写两段），
   减少 `op` 依赖链；预期 <2%。
1. **两例一批**：把两行的扫描/解析/格式化放进同一迭代（64B 窗口找两个换行），
   摊薄循环控制并让两条格式链并行。这是唯一可能再拿 5–10% 的结构性改动
   （本轮没做：预计收益 3–5%，且 `emit_case` 两调用点有 outline 风险）。
2. 17–18 位（21% 的行）目前走一条数据相关分支（v3 的 brm +45k ≈ 0.7M cycles）；
   若能无分支地把 1–2 位高位折进 256-bit 链，可回收这部分。
3. 格式化仍是 33 cyc/例：32B scratch 拷贝经 v5 证明不是瓶颈，4 次除法 + 5 次 40KB 表查
   （~1.0 L1 miss/例）是地板；除非换成无表的 SIMD 十进制转换，否则不建议再动。

## 8. 文件
- 交付：`deliver/ADD_DEC_v2.cpp`（21.18M）、`ADD_DEC_v3.cpp`（20.79M）、`ADD_DEC_v4.cpp`（19.87M）、`ADD_DEC_v5.cpp`（**17.90M，终版**）
- 生成器：`work/make_ad_v2.py`（基础改造）、`work/ad_gen_v7.py`（v3 的两项改动）
- 变体：`work/adddec_pf0/256/512/1024/2048.cpp`、`adddec_v3..v9.cpp`、探针 `adddec_probe_*.cpp`
- 脚本：`work/ad_eval.py`、`work/ad_batch.py`、`work/ad_cmp.py`（交错 A/B）、
  `work/ad_probes*.py`（成本探针）、`work/advd_gen.py`/`advd_run.py`（七组对抗 + oracle）
3. 末尾 4 次除法可用 2 条 `vpmuludq` 同时算 `/1e4` 与余数，缩短依赖链。


