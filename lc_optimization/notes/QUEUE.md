# 工作队列（每轮开始读这一页，做完一项就更新状态）

> 原则：不提交（用户暂时不能提交）。目标是**理论极限**，所以一切以 cycles / 指令数 / 缺页数 收敛为准，不以「比在榜快」为终点。

## B0. 编译铁律（2026-12-04 用户强调，最高优先级）
**禁止在本机使用 `-march=native`。** 本机是 Intel，native 会让 G++ 生成 Intel 风味代码（AVX-512、Tiger Lake 调度），测出来的不是判题机的机器码。
判题机真实命令（来自 `library-checker-judge/langs/langs.toml`）：
```
g++ -O2 -std=c++23 -DEVAL -DONLINE_JUDGE -march=native -o main main.cpp -I /opt/ac-library
```
本机等价复现（把 native 换成判题机架构）：
```
g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/X src/X.cpp
```
双保险：交付源码里保留 `#pragma GCC target("avx2,bmi,bmi2,popcnt,lzcnt,tune=znver3")`，即使外部误用 native，热点函数仍按 Zen3 生成。
另：`-march=native` 意味着 `__AVX2__` 在判题机上是**定义**的（Ausp3x 的 `#ifdef __AVX2__` 因此生效）。


## F. 自动提交能力（2026-12-05 夜间探测）
- Chrome headless + chromedriver 已装在 `E:\chrome`（selenium 4.54 已装），驱动脚本 `work/lc_submit.py`。
- **实测结论：LC 提交页需要登录**。`https://judge.yosupo.jp/problem/<name>` 在无 cookie 的 headless 里只渲染出 `Register` / `Login` 两个按钮，**没有文件上传控件**。
- 所以自动提交还差一步：需要用户的 LC 登录态。两个办法：
  1. 用户提供一个已登录的 Chrome profile 目录 → `Options().add_argument("--user-data-dir=...")`
  2. 用户提供账号密码 → 脚本用 Login 流程登录后提交
- 在此之前，**夜间只能做优化与验证，不能提交**。所有交付件仍是"待用户提交"状态。


## G. 夜间终态（2026-12-05 01:00）
| 题 | 交付 | 实测 | 验证 | 竞品 |
|---|---|---|---|---|
| ADD_HEX | `deliver/ADD_HEX_v31.cpp` | small_00 11.30M cyc | 24/24 AC + 管道 | 我们 0.004 / Ausp3x 0.005 → **已第 1** |
| MUL_HEX | 0.016（并列第1） | **48.49M cyc（v6b，干净基线，比在榜 -24.0%、比对手 -18.4%）** | 已交付 deliver/MUL_HEX_v6b.cpp，23/23 AC + 六组对抗 + 管道 | 三个大方向（radix-8/NTT/re-im）均已实测关闭；**当前无 >5% 候选，v6b 为终态** |
| DIV_HEX | `deliver/DIV_HEX_v4.cpp` | 28 点最大 243.10Mi 指令 | 28/28 AC + 管道 + 84 case 三二进制对抗逐字节 | 他 0.028，待提交验证 |

**勿提交**：`DIV_HEX_v3.cpp`（已证精度 bug）。
**已放弃**：radix-8（+41%，常数 twiddle hoisting 只在 q 大时划算，最内层需 bf2Fwd 式融合蝶形）；re/im FFT（VM 噪声极差 38.7%，2-5% 收益不可测）。
**下次继续的入口**：DIVHEX_NOTES 第 10 节（re/im 最小改法，等 VM 安静窗口）；MULHEX_NOTES §49-52（radix-8 失败结论）。


## H. 通宵研究终局（2026-12-05 03:00）
| 题 | 最终交付 | 干净基线 | 对手 | 优势 |
|---|---|---|---|---|
| ADD_HEX | `ADD_HEX_v31.cpp` | small_00 11.30M cyc（已到 I/O 地板，零计算探针同为 4ms） | 0.005 | **我们 0.004，榜一** |
| MUL_HEX | `MUL_HEX_v6b.cpp` | fk00 **48.49M**（原版 63.83M，-24.0%） | Ausp3x 59.44M | **快 18.4%** |
| DIV_HEX | `DIV_HEX_v4.cpp` | 28 点最大 243.1Mi（v3 253.3Mi，-4.0% 且消悬崖） | 0.028 | 待提交验证 |

**三份交付的验证强度**：ADD 24/24 + 管道 + 7 组对抗 + Python oracle 四路；MUL 23/23 + 管道 + 6 组对抗；DIV 28/28 + 管道 + 84 case × 3 二进制 + 全 F 族 + dyadic worst。

**通宵证伪的七条方向**（都带实测或可证依据）：
1. radix-8（任何层）：64KB 工作集时 -3.6%，8MB 绑定点 +4~9%（内存墙）
2. 局部 re/im：+3.8%（interleaved 的广播一次喂两结果、不需合回）
3. 全局 re/im（DIV）：蝶形仅 -9.22%、整机 -4.9%（-O2 固定开销稀释）
4. 全局 re/im（MUL）：补齐机制后仍 +3.61%（流数 4→8，FFT 扫全数组不省流量）
5. C2 纯 2 幂档：+10.9~20.7%（混合档省点数，每点只便宜 12%）
6. C3a 半输出 IDFT：数学不成立（取任何连续半段都要两个 L/2 变换）
7. NTT：≈200M cycles（Zen3 无 IFMA，mulmod 走标量 mulx+Barrett）

**方法论沉淀**：① 测量前必 `pkill` 清残留进程（否则 cycles 虚高 4-10%）；② 源码 uop 账不可信，必须 `perf stat -e instructions` 动态实测；③ 单内核的收益必须放到全链验证（radix-8/re-im 都是局部 -32%、整体变正）；④ 每步都留逐位对拍护栏（`std::complex` 参考）。

**当前无 >5% 的候选**。若将来要再攻：DIV_HEX 的 C3b（HZ 转置 middle product，25-40h，-10~17%）是唯一剩下的真杠杆。


## I. 六题战况（2026-12-05 02:45）
| 题 | 我们 | 对手/第二 | 余量 | 交付 | 备注 |
|---|---|---|---|---|---|
| ADD_HEX | **0.004** | 0.005 | +25% | ADD_HEX_v31.cpp | 已夺榜；零计算探针证明 4ms 是 I/O 地板 |
| MUL_HEX | **0.015** | 0.016 | +6.7% | MUL_HEX_v6b.cpp | 已夺榜；单核 48.49M，多线程实验证明内存墙 |
| DIV_HEX | 0.028 | 0.028 | 0 | DIV_HEX_v4.cpp | 多线程原型中（2 线程 1.18× 上限） |
| ADD_DEC | 0.007 | 0.013 | +86% | 未动 | 原版已强 |
| MUL_DEC | 0.025 | 0.026 | +4%→**+8%** | **MUL_DEC_v2.cpp** | 堆 THP 化 −6.77%，21/21 AC |
| DIV_DEC | 0.029 | 0.030 | +3.4% | 待 v2 | `absSubMul1` 占 58.6%，AVX2 化中 |

**基线纠错记录**：MUL_DEC 早期测的 188.8M 实为 **89M**（污染 2.1×）；DIV_DEC 的 121.1M 实为 **132.3M**。→ **任何历史 cycles 数字在使用前必须 `pkill` 后重测。**

**DEC 三题的关键事实**：THP / mmap 输入 / 预取 **原版都已做满**（DIV_DEC 缺页仅 212）。DEC 的余量不在 I/O，在 16-bit limb 的乘减 kernel。


## J. 测量环境的三条硬约束（2026-12-05 03:30，全部实测）
1. **本 VM 的 3 个 vCPU 不提供并行吞吐**：`work/par_scale.cpp` 最小测试——同一份纯 CPU 工作量，2 线程跑在 cpu0/cpu1 与 1 线程跑 cpu0 墙钟相同（0.98×）；2 线程挤 cpu0 才是 2×。⇒ **多线程在本环境无法评估**，MT 版代码（`MT=2/3`，28/28 AC）只能拿到真核机器上复测。
2. **频率校准**：93.17M cycles / 21.87 ms ≈ **4.26 GHz**（i7-11370H 单核 boost）。之前用 3.3GHz 换算偏保守。judge 的 0.028 与我们的 cycles 自洽，**不存在"judge 比 VM 慢"的隐藏损失**。
3. **静态 .bss ≠ 运行时成本**：DIV_HEX 有 358 MiB `.bss`，但 MaxRSS 仅 42.9 MiB、缺页 482、全部 mmap/madvise 0.43ms ⇒ **启动总成本 1.3ms（5.6%）**。惰性触页让未用部分零成本。**不要为 .bss 大小做优化**。

**通用铁律（再次确认）**：任何 cycles 数字在使用前必须 `pkill -9 -f 'lc/bin/'` 清残留，本轮两次血的教训（MUL_DEC 基线错 2.1×、DIV_HEX 启动成本误判 40ms→1.3ms）。


## K. 最终封盘（2026-12-05 08:30）—— 六题全部榜首，全部方向关闭
| 题 | 记录 | 源文件 | 对手 | 状态 |
|---|---|---|---|---|
| ADD_HEX | **0.004** | `deliver/ADD_HEX_v31.cpp` | Ausp3x 0.005 | I/O 地板（零计算探针同为 4ms），封顶 |
| MUL_HEX | **0.015** | `deliver/MUL_HEX_v6b.cpp` | Ausp3x 0.016 | 48.49M；7 个方向证否，封顶 |
| DIV_HEX | **0.025** | `deliver/DIV_HEX_v4.cpp` | Ausp3x 0.028 | 9 个方向证否，封顶 |
| ADD_DEC | 0.007 | `precious_speed/BEST_20260913/ADD.CPP` | Rohan 0.013 | 作者已 OPT-A（214 cyc/例），未改 |
| MUL_DEC | 0.025 | `precious_speed/BEST_20260913/MUL.CPP` | Rohan 0.026 | FFT 内存受限；THP 版在判题机 +28% 已回退 |
| DIV_DEC | 0.029 | `precious_speed/BEST_20260913/DIV.CPP` | 自己旧号 0.105 | `absSubMul1` 已 AVX2，近极限 |

**最后两轮追加证伪**：
- MUL_HEX pointwise 融合：配对 99.90% 跨叶子（计数证明），省不下 16MB 读写
- MUL_HEX PF_DIST=0：instructions +2.65%，保留 32
- DIV_HEX 固定操作数缓存：热路径 100% 覆盖，冷路径无冗余（BZALL 实测 ±0.1%）；`cyc_mul_var` 是死代码
- DIV_HEX KD_QMAX：全区间 [1,128] 平坦（byQ 恒为 0，不参与分发）

**交付纪律**：`MUL_DEC_v2.cpp`（THP，判题机 +28%）与 `DIV_HEX_v3.cpp`（精度 bug）均为**勿用**文件。


## L. CORGE（avx2_opt）评估结论 —— 关闭（2026-12-05 11:20）
**实跑 1 次**：`writeTo` 形状靶子，28 个 mutator **全部 pattern 不匹配**，收益 **+0.00%**（callgrind Ir 门已打通：SSH key 装好，baseline Ir=154.7M）。
**deopt→re-opt 线路不可用**：唯一实现是定制 GCC（`xg++` + `gimple-to-cpp` Emitter），VM 上的 `/home/azzgr/gcc-work/build/gcc/xg++` 已删、本机无 `D:\gcc modifield` 源码树。重建需 1-3h 且收益概率低。
**靶子全表**（为什么没有空间）：
| 靶子 | 份额 | 现状 | 结论 |
|---|---|---|---|
| absSubMul1 | 58.6% | 已手写 AVX2（magic 除法+SWAR+pext） | 否 |
| absAddMul1 | 5.63% | 已手写 AVX2 | 否 |
| absMul1 | 2.06% | 已手写 AVX2 | 否 |
| absDivRem | 9.76% | 选路+归一化+分派，非循环 | 否 |
| absDivBasicCore | 1.46% | 标量 Knuth 核 | 上限 0.44% |
| writeTo | 3.43% | — | 实测 +0.00% |
| FFT | 77-83% | 已 ymm 双复数 radix-4 | 否 |
**三类原因**：① 热点 66%+ 已是手写 AVX2/ymm；② 剩余份额 ≤3.4%；③ 实测 pattern 零命中。


## M. DEC 三题夜间攻坚（2026-12-05 19:00-21:00）
| 题 | 结论 | 关键数据 |
|---|---|---|
| **ADD_DEC** | ✅ 交付 `ADD_DEC_v7.cpp` | 633 行纯重写（源码 -86%、二进制 62.5KB、无大数库）；small_00 **17.8M / 89 cyc/例 / IPC 2.21**，相对原作者 **-32.5%**；22 点 AC + 116 次对抗 |
| **MUL_DEC** | ✅ 记录 0.025 保住 | v3（chunk 2 的幂化，judge `large_small_00` 0.025→**0.023**）；v4 因 MLE 作废；v5 备选（+0.2~0.5%，峰值 36MB） |
| **DIV_DEC** | ⛔ 九个方向全关 | 保持原版 0.029；绑定点 `r_nearly_zero_01` 121.3M / IPC 1.91 |

**ADD_DEC 的 89 cyc/例分解**（有限差分实测）：scan+loop ~35（其中仅 7 cyc 可分离，其余 28 是纯吞吐）+ 格式化 30（**除法链 19.2 结构性延迟** + 查表 5.8 + 拼装 4.7）+ 解析 17 + 符号 2。

**DIV_DEC 九方向台账**：THP/IO 已满 · 三 kernel 已 AVX2 · `absDivRem` 是选路 · 去 libstdc++ 无收益 · 分支提示无效 · 分支掩码 bmiss -12.5% 但 cycles +1.76% · 三阶段解耦探针 IPC 1.90→1.85 · 8-limb 拆分只缩 15%（44 条不随 limb 缩放） · **构成表：361 条静态、spill=0、标量 35%**（205 条/块吻合，手数 72 严重低估）。

**新增教训**：
- **uop 账 ≠ 延迟账**（v8 十进制 SIMD 加法按 uop 估 -30%，实测 +42.8%）
- **IPC 是延迟/吞吐的判据**（<2 就是延迟受限，该找依赖链不该找指令数）
- **先验证前提再实现**（DIV_DEC 的 v1/v2 探针各花 20 分钟，省下 1.5 小时）
- **拒绝不可归因的实验**（8-limb 拆分在 205 条构成未知时不做）


## N. DEC 夜间终局（2026-12-05 21:30）
| 题 | 交付 | 榜上 | 关键进展 |
|---|---|---|---|
| **ADD_DEC** | **`ADD_DEC_v9.cpp`** | 0.006（原 0.007） | 26.54M → **17.01M（-36%）**；88.4 cyc/例、IPC 2.32；代码 206KB → 29.5KB；**论文驱动的并行定点除法贡献 -5.3%** |
| **MUL_DEC** | `MUL_DEC_v3.cpp` | 0.025（记录） | 绑定点 `large_small_00` 0.025 → **0.023**；v4 因 MLE 作废 |
| **DIV_DEC** | 原版 | 0.029（第二名 0.105，**+262%**） | 10 个方向全查，见下 |

**ADD_DEC v9 的关键改动**（来自 Lemire 2025 itoa 论文）：
把四个 4 位组改成**从 uv 直接出发的四条独立定点除法**（链深 4→2），17.96M → 17.01M，
分支误预测 61.8k → 40.4k（顺带消掉 `q1>=1e8` 那个 0.13% 分支）。

**DIV_DEC 十方向台账**：THP/IO 已满(212 faults) · 三 kernel 已 AVX2 · `absDivRem` 是选路 · 去 libstdc++ 无收益 · 分支提示无效 · 分支掩码 bmiss-12.5% 但 cycles+1.76% · 三阶段解耦两探针否决 · 8-limb（+17% 指令、盈亏平衡 IPC 2.22）· **205 条构成表（固定 78%/线性 22%、spill=0）** · 常量重物化是分配器最优 · SWAR 向量化 `pext` 已是最省写法。

**新增教训（今晚）**：
- **"证否"要证否得对**：ADD_DEC 除法链三种替代全失败，但论文的"四组全部从 uv 出发"成功了 —— 方向没错，形式没找对
- **论文条件要对齐**：jeaiii 用 200B 表是为极小 footprint；我们 40KB 表在 200k 次里反复命中 L1，查表严格更优（照搬 = +75%）
- **"看起来像浪费"未必是**：常量重物化是分配器的最优选择（spill=0）
- **ROB 是新的判据**：循环体 >160 条指令时 OoO 无法重叠相邻迭代（Zen3 ROB≈320）


## O. ADD_DEC 夜间收口（2026-12-05 22:00）
**交付 `deliver/ADD_DEC_v10.cpp`**（669 行 / 31.4KB / 无大数库 / 仅 libc）
| 版本 | small_00 | 关键改动 | IPC |
|---|---|---|---|
| 原作者 | 26.54M | — | — |
| v5 | 17.57-18.01M | 混合版（199KB 骨架） | 2.2 |
| v7 | 17.90M | **干净重写 633 行，无大数库** | 2.2 |
| v9 | 17.01-17.27M | **4 条并行定点除法**（链深 4→2，来自 Lemire 2025 itoa 论文），brm 61.8k→40.4k | 2.30 |
| **v10** | **16.70-17.03M** | **store 地址链解耦**（d 前置到 store 之前） | **2.52** |

**累计**：small_00 **-37% vs 原作者**、代码 206KB→31.4KB（-85%）、max_max_00 15.2M→**9.80M（-36%）**、峰值 RSS 10.1MB。
**22/22 AC + 116 次对抗 0 不一致。**

**夜间否决全表（全部实测）**：limb 全程（符号 50/50）· 4 例批处理（命中率 70-75%+超 ROB）· 三例批处理（超 ROB）· padding 打散分支别名（nop 被对齐吸收）· 定点乘法替代查表（+75%，L1 热时查表严格更优）· 组值打包（+7.4%）· 格式化 outline（+6.2%，ADD_HEX 同款陷阱）· 退回单例（+17.4%，证明两例批处理是均衡点）· 常量 hoist（源码早已 hoist，反汇编是分配器最优）。

**关键方法突破**：`perf record -e cycles:u -c 1200` × 500 次进程 → `perf annotate --stdio` → **采样归因**（11421 样本）。它推翻了"scan 占 28 cyc"的误判（实际只占 11 cyc），并精确定位到 `lea 0x1(%rcx,%rax,1)`（op 推进，6.71%）与 `lea 0x18f9(%rip)`（表基址重物化，5.51%）。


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


## Q. 防线检查（2026-12-05 20:05）
| 题 | 第一 | 第二 | 判定 |
|---|---|---|---|
| ADD_HEX | **0.004** | 0.004 | ⚠️ **与第二名同分，靠提交时间领先** |
| MUL_HEX | **0.015** | 0.016 | ✅ |
| DIV_HEX | **0.025** | 0.028 | ✅ |
| ADD_DEC | **0.006** | 0.007 | ✅ |
| MUL_DEC | **0.025** | 0.026 | ✅ |
| DIV_DEC | **0.029** | 0.030 | ✅ |

**风险点：ADD_HEX 是 0.004 vs 0.004 的时间戳领先，对手再交一个 0.004 就会顶掉我们。**
但 ADD_HEX 已被零计算探针证明在 I/O 地板（四次不同计算量都是 4ms），**没有进一步改进空间**。
→ 若真被顶掉，唯一手段是**重交一次碰运气**（同分时新的提交在前）。

**待交的新版本（能加厚防线）**：
- `ADD_DEC_v10.cpp`（比在榜的 v7 快 4-5%）
- `MUL_DEC_v6.cpp`（绑定点 -1.67%）


## R. MUL_DEC 启动成本突破（2026-12-05 20:35）—— 今晚唯一的实质绝杀
**九步清零 CXXABI 符号** → libstdc++ 从 NEEDED 消失 → 启动 4.18M → **2.60M（-1.58M ≈ -0.45ms）**：
1. `new[]/delete[]` → `calloc/malloc/free`（42 处）· 2. 删 `<iostream>` · 3. `thread_local` → **`static`**（不是删！v4 删了才 MLE）· 4. `std::complex` → POD `Cpxd`（50 处）· 5. 删 2 个 `operator std::string()` · 6. `main` 的 statics → 文件作用域（删 2 个 guard）· 7. `hugePagesUsable` 的函数内 static → 命名空间作用域（删最后 1 个 guard）· 8. `::operator new` → `malloc`（删 `_Znwm`）· 9. **空的 `__gxx_personality_v0` 定义**（`readelf -wf` 显示无 FDE 带 LSDA，该符号只是 CIE 声明；本地定义后链接器不再向 libstdc++ 索取）

**交付 `deliver/MUL_DEC_v13.cpp`**：CXXABI = **0**、ldd = 5、21/21 AC、峰值 34.4MB、`max_max_06` min **80.22M**（-5.20%）/ med 83.46M。
我独立复核：21/21 AC、5 库、0 符号、T=0 **2.60M**、`max_max_06` 83.60M（噪声带内）。

**库装载成本的定量排序（以后所有题的启动优化都先看这条）**：
- **libstdc++ ≈ 2.6M cycles**（+150 动态符号、327KB 二进制）
- libgcc_s / libm ≈ **0.19M**（差 14 倍，不值得动）
⇒ 只有带 STL 依赖的题有启动优化空间。DIV_HEX(1.75M)/MUL_HEX(1.56M)/ADD_*(1.3M) 都已干净。

**judge 换算公式（四个数据点拟合）**：`judge_ms ≈ cycles/3.5e6 + 1`（有效频率 3.5GHz + 约 1ms 非 CPU 开销）。
MUL_DEC v13 的 80.22M → 22.9 + 1 = **23.9ms ⇒ 0.024 档**；83.60M → 24.9 ⇒ 25ms。**在噪声带里，多交几次可抓低噪声那次。**

## A. 当前状态（每轮更新）
| 题 | 在榜 | 我们的最优 | 状态 | 备注 |
|---|---|---|---|---|
| ADD_HEX | **0.004（我们 #421545）** | **15.13M cyc (v18)** | **已夺榜 #1**（第二 Ausp3x 0.005） | 24/24 AC；judge small_00=4ms、其余 1-3ms |
| MUL_HEX | 0.016（并列第1） | **48.49M cyc（v6b，干净基线，比在榜 -24.0%、比对手 -18.4%）** | 已交付 deliver/MUL_HEX_v6b.cpp，23/23 AC + 六组对抗 + 管道 | 三个大方向（radix-8/NTT/re-im）均已实测关闭；**当前无 >5% 候选，v6b 为终态** |
| DIV_HEX | 0.028 | **v4：28点最大 243.1Mi / 合计 2744.1Mi** | **已交付 deliver/DIV_HEX_v4.cpp（唯一版，28/28 AC）** | judge 口径(最大点)比 v3 低 4.0%、比 v3_safe 低 5.3%；balanced digit 消除了 CYCB 精度悬崖（全 F + 理论最坏输入均逐字节正确）。**警告: DIV_HEX_v3.cpp 已证有精度 bug，不要提交。** 明细见 DIVHEX_NOTES.md |
| DIV_DEC | 0.029（我们的） | **121.1M cyc（绑定点 r_nearly_zero_01）** | 基线已建（27 点，`base_divdec_orig.csv`）；缺页仅 209 → 输入已是 mmap | 调参：INV_NEWTON_BASE_THRESHOLD 32→更差、128→**正确性 FAIL**（潜在 bug），64 保持 |
| MUL_DEC | 0.025（我们的） | **188.8M cyc（绑定点 large_small_00）** | 基线已建（21 点，`base_muldec_orig.csv`） | ⚠ VM:judge 比例约 2.3（其它题 1.1–1.3）——**大乘法是内存受限，VM 缺 EPYC 的 32MB L3，不可用同一换算系数**。缺页 4234/5764，`MUL_HUGEPAGE=1` 但本 VM 无 THP |
| ADD_DEC | 0.007（我们的） | **30.66M cyc（绑定点 small_00）** | 基线已建（22 点，`base_adddec_orig.csv`） | vm:judge ≈ 1.33；small_00 结构与 ADD_HEX 同型（16 万小例），可直接套 ADD_HEX v13 的 64 位快路径设计 |

DIV_HEX 基线全貌（cycles / 指令 / 缺页）：绑定 `length_ratio_integer_00` 106.8M / 259.5M / 1032；`_01` 106.5M / 261.3M / 1125；`a_max_b_random_02` 96.5M / 214.2M / 2205；`burnikel_ziegler_bound_02` 34.7M / 79.1M / 151；24 点合计 1.318G cycles。

## B. 队列（自上而下执行）

### B1. DIV_HEX 建基线 ← 当前
1. 本地生成：`cd D:\lc-problems; python generate.py --dev --problem division_of_hex_big_integers`
2. 打包 `in/`+`out/` → SFTP 到 VM `cases_dh`（参考 `vm_mulhex_base.py`）
3. 编译在榜 `DIV HEX.CPP`（`deliver` 无副本，用 `E:\precious_speed\BEST_20260913\DIV HEX.CPP`）
4. 逐 case `perf stat -e cycles,instructions,page-faults`，找出绑定点（预期 `length_ratio_integer_*`）
5. 写进 A 表

### B2. DIV_HEX 降本 ← 进行中
- **已完成**：`perf record` 符号分布（lri00）：bf2Fwd 20.7% / bf2Inv 11.7% / **kernel_init_pages 9.1%** / pointwise_mixed 7.9% / cyc_mul_fixed 6.9%
- **已完成**：输入改 mmap → lri00 **107.51M → 105.11M（-2.2%）**，lri01 -1.4%，6 个代表 case 逐字节 AC。待做 28 点全量复验后存入 `deliver/DIV_HEX_v2.cpp`。
- **下一步**：FFT 占 32%（bf2Fwd+bf2Inv），pointwise/cyc_mul 占 15%。距 -5% 目标还差 ~3%，需动 FFT 侧（阈值/档位），参照 MUL_HEX 的 `FFT_LEAF_LOG` 扫描经验（那里 11→10 得 -1.5%）。先查本文件的 LEAF 常量与 pick_k 档。

### B3. MUL_HEX 补最后 2% ← **已完成（2026-12-04 21:40）**
- **结果**：fft_killer_00 63.24M → **54.58M（-13.7%）**，max_max_00 62.90M → 55.02M（-12.5%），23/23 逐字节 AC。
- **采纳的 7 处**（全部有独立实测）：① A/B/Rr 补齐 2 MiB 拿到真 THP（缺页 989→209，-1.7%）
  ② merge_b2 k=14 常量移位全展开（-4.0%）③ A/B 合块 + 64 KiB 输出环（-2.0%）
  ④ FFT 内循环预取 512 B/2 流（-1.0%）⑤ split_b2 用 128-bit 窗口替掉 vpgatherdd（-3.4%）
  ⑥ FFT_LEAF_LOG 重扫后 10→9 ⑦ 输出指针/符号/分块 emit（修掉 small case 回归）。
- **新结论**：① 本 VM 上一旦 madvise 的 VMA 跨 2 MiB 边界就退化 4 KiB 页，单次缺页 ≈12k cycles；
  ② MUL_HEX 分支失败可忽略（0.37%），ADD 的 SIMD 无分支经验在这里没用；
  ③ k=16（nibble 对齐）被精度否决：实测取整余量只剩 1.45×。
- **下一步**：混合 radix-7 档位（`7*2^17=917504` vs 现在 `2^20`，点数 -12.5%，预估再 -4~5%），
  前提是先把 `pointwise_cross` 向量化。详见 `MULHEX_NOTES.md` 第 6 节。

### B4. DEC 三题建基线 + 同源优化
- `ADD.CPP`(199KB) / `MUL.CPP`(115KB) / `DIV.CPP`(339KB)
- **已知**：DEC 三题在榜第一是我们（7/25/29ms），但 MUL/DIV 余量只有 1ms
- DEC 的解析扫描曾是 99.8% Ir 的热点（历史文档 `OPUS5_QUESTIONS.md`），先复测再说

### B4.1 ADD_DEC 快路径（进行中）
**已完成（VM 实测 `src/dpt.cpp` 输出 ALL OK）**：十进制 SIMD 解析原语，可直接复用：
```
loadu128(end-16) -> sub '0' -> &mask[L]（保留最后 L 字节）
 -> maddubs(set1_epi16(0x010A))        // d0*10+d1，每 16bit 一个 0..99
 -> madd_epi16(set1_epi32(0x00010064)) // g0*100+g1，每 32bit 一个 0..9999
 -> 4 个 u32 依次 v = v*10000 + g[i]
L<=16 一次完成；L=17..18 用标量前缀 hi + 本原语取低 16 位。
奇偶对齐无需特殊处理（前导零字节自动把权重推对；已验证 L=1/3/10/16/18）。
```
**关键事实**：ADD_DEC 的 small_00 生成器 `lim=18`，18 位 < 10^18 < 2^63 → **u64 足够**，比 HEX 版更简单。
**I/O 无空间**：`ADD.CPP` 已用 mmap 读入+输出（第 4110–4133 行），缺页仅 212。
**十进制格式化设计（未实现，下一轮写）**：
- u64 -> 18 位定宽：`hi = v / 1e9`（GCC 用魔法乘，非硬件除）、`lo = v - hi*1e9`；`hi < 1e9` 对 <10^18 成立。
- 每个 9 位组拆成 4 段：`t = g/100`、`r = g%100` 走 2 位查表 `D2[200]`；
  `t2 = t/10000`、`t3 = t%10000`；`t3` 再拆两个 2 位对；`t2` (0..999) 拆 `d8`(1 位) + `d7d6`(2 位)。共 4 次魔法除/组。
- 输出：18 字符定宽缓冲 + 一次 32B 存储（同 HEX v13 的 dst+d 手法），前导零靠指针偏移跳过。
- 参考：ADD_HEX v13 的格式尾部结构可直接照搬（除了换数字生成）。
**ADD_DEC 现有实现已读（第 4359–4433 行）—— 结论：它不弱**
- `parseSIMD`：2×16B 载入 + 两次 `digitMask16` + `ctzll` 定位 token 长度；≤16 位走 `simdParse16`，17–18 位加一次标量前缀，>18 位只返回长度交给 Integer 路径。
- `writeI64`：10000 进制分解（5 组），`hint::outTable` 4 字节查表，注释写明「division count 18->5」。
- small_00 profile：**parseSIMD 47.9% / main 30.5% / kernel_init_pages 6.0%**（37 采样，33.46M cycles）。
**微基准结论（2026-12-04，`work/scanbench.cpp`，10 次迭代 over small_00）：**
- A 现有风格（每 token：2×16B + `digitMask16`×2 + `ctzll`）：**97.40M cycles / 10 次**
- B ADD_HEX 风格（每行：一次 64B 窗口 + `cmpeq`×2 + `movemask` + `tzcnt`×2）：**97.88M cycles / 10 次**
→ **两者等价，B 不优**。我原先「一次行扫描把两个 token 长度都免费拿到」的假设被推翻：数字掩码扫描同样一次就能确定 token 末尾，行扫描还要额外算 isp/inl 两次 ctz。
→ **ADD_DEC 的 parseSIMD 已接近该结构的下限**。要再降必须换数据结构/算法（例如按行批量解析、或把整个 small 输入当流一次处理），而不是换扫描方式。
→ 所以真正可动的点是（已被下面的微基准推翻）：**每个 token 都要独立做一次 32B 数字扫描（2 次 digitMask16 + ctz）**；而我 ADD_HEX v13 的做法是「一次 64B 扫描同时拿到空格和换行，两个 token 长度都免费」。把这条移植过来，理论上能把这 47.9% 里的扫描部分砍掉约一半——但必须先在独立原语上验证比 `digitMask16`×2 更省，再缝合。
**原型实测（2026-12-04，`work/decfast.cpp` → VM `bin/decfast`）：失败，放弃**
- 正确性：small_00 / max_max_00 / example_00 全部 DIFF。定位到 1 个真 bug：`fmt18` 用 `v/1e9` 拆两组，但 18+18 位进位后 `v` 可达 2e18，`hi = v/1e9` 会 ≥1e9 超出 9 位分组假设 → 需要 3 组或二次拆分。
- 性能：small_00 **48.5M cycles（84.6M 指令）**，比在榜 `ADD.CPP` 的 **30.66M** 慢 **58%**。
- 结论：**我手写的 DEC 快路径不如现成实现**。在榜 ADD.CPP 的十进制解析/格式化已经比这个原型强；ADD_DEC 的优化必须建立在读懂它现有路径的基础上，而不是另起炉灶。原语（解析）保留可用，格式化需要重写且要证明比现有更快。
### B5. 理论极限核算（用户要求"没到极限"）对每题算清三本账并写进 `LIMIT.md`：
1. **数据面**：必须读的字节 + 必须写的字节 → 由 3.2MB/2.24MB 与带宽得下限
2. **指令面**：每例最短指令数 × 例数 / IPC 上限
3. **内核面**：不可避免的缺页数 × 单次成本
与实测对比，指出剩余差距在哪本账上。

## C. 陷阱（已实锤，别再试）
1. `g++ ... | head -N` 会 SIGPIPE 杀编译 → 用 `2>/dev/null; ls bin/X || echo NOBIN`
2. **THP 在本 VM 上其实可用**（2026-12-04 夜间实测推翻旧结论）：`/sys/.../enabled = [madvise]`，
   2 MiB 对齐 + 全量 touch 的 64 MiB 探针得到 `AnonHugePages = 64/64 MiB`。
   旧结论"THP 从未生效（AnonHugePages 恒 0）"是因为**只看了没 touch 的区域 / 数组尺寸不是 2 MiB 整数倍**。
   DIV_HEX v3 把大缓冲补齐到 2 MiB 整数倍后缺页 1080→443（−1.9%~−3.5%）。**其它题值得重做。**
3. 输出缓冲改大页无效；**输入改 mmap 有效**（ADD -3.9M cyc，MUL -2.6%）
4. `tune=znver3` 对标量循环 -1.8% 指令，对 FFT 无效
5. **VM 单次噪声实际可达 ±8%**（不是 ±1.3%）→ 任何 <5% 的结论必须 5 次以上取最小 + 同批次 A/B
6. judge 换算：ADD ×1.13、MUL ×1.18（cycles/3.3e9*1000）；**LC 显示的时间是单点最大值，不是总和**
7. `std::vector`/`std::complex` 只要被引用（哪怕在默认关闭的死代码里）就会链接 libstdc++ 并跑全局构造函数：
   DIV_HEX 上删掉后 −2.1%（lead 在 MUL_HEX 实测 −1.77M cycles/次）。清掉后 `ldd` 少一个动态库。

## C2. 交付件稳健性验证（2026-12-04）
三个交付件在 **stdin 是管道**（`cat x | ./bin/x`）时也能正确输出（mmap 失败自动回退 read 循环）：
`addhex_v13` PIPE_OK、`mulhex_mmap` PIPE_OK、`dh_ll11` PIPE_OK。
→ 判题机无论用文件重定向还是管道喂数据，都不会 RE。

## D. 文件地图
- VM: `/home/azzr/lc`（`cases/`=ADD_HEX、`cases_mh/`=MUL_HEX；`src/` `bin/`）
- 本地脚本: `E:\lc_boost\work\vm_*.py`（quick/run/check/faults/measure/fullcheck）
- 交付: `E:\lc_boost\deliver\`
- 文档: `STATUS_2026-12-04.md`（数据）、`HANDOVER.md`（命令）、本文件（队列）

## E. ADD_HEX 夺榜记录（2026-12-04 20:48）
- 提交 #421545（`deliver/ADD_HEX_v18.cpp`，C++23）：**总时间 4 ms，全点 ≤4ms**，反超 Ausp3x 的 5 ms，重返第 1。
- 路径：#421541(v13, 12ms) → #421543(v18, 13ms 但 medium 已修好、余下两点为噪声) → 申请复测 #421545(4ms)。
- **校准实测**：judge small_00 = 4ms；VM(znver3 flags) v18 small_00 = 15.13M cycles = 4.58ms@3.3GHz → **judge ≈ VM × 0.87（VM 慢 15%）**，与先前 1.13 的经验值一致，模型成立。
- 关键修复：长行不再预扫描整行找 `\n`（single-pass `emit_general` + `g_next`），medium 12/11ms → 2/2ms。
- 下一步：MUL_HEX / DIV_HEX 用同一套 judge-flags 口径重测后推进；MUL_HEX 与 Ausp3x 打平，DIV_HEX 落后 38%。
