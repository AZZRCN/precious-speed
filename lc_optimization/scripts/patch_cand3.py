import sys
p = r"E:\lc_boost\DIVHEX_CANDIDATES.md"
s = open(p, encoding="utf-8").read()

# ---- 在 C3b 小节里插入阶段1 实测（替换其"做法/预期收益"之前的部分）----
anchor = "## 3. C3b：`fm_*` 真 negacyclic middle product（天花板最高、风险最高）\n"
assert anchor in s
j = s.index("### 做法", s.index(anchor))
TEST = r'''### 3.5 阶段 1 实测（2026-12-05 03:1x，独立原语 `work/bench_mp.cpp`）—— **门禁未过，C3b 停手**

harness 做法（按 lead 的纪律，**不手抄源码**）：
`#define main v4_main` + `#include "DIV_HEX_v4.cpp"`，直接调用交付版的 `mulg`（full）与
`cyc_prep`/`cyc_mul_fixed`（环形）机器，另在 harness 内写**朴素整数卷积**做逐位对拍。

#### 正确性（先证明参考可信，再谈成本）
```
[check] mulg vs naive_mul 全等: YES          <- 交付版的 full 乘法 = 朴素卷积，参考可信
[check] cyc_mul_fixed == full mod (B^mc-1): YES   <- 环形机器也精确
[check] mc(=304) >= 2n(=600)? no  => 单次 cyc 的代表元长度不足, 必然折叠
```
第三条是关键：`cyc_mul_fixed` 给出的是 `c_low + c_high` 折叠后的**一个** < B^mc 的数，
`mc < 2n` 时**信息已经混合**，单次环形卷积无法分离出高半段。

#### 成本（instructions，perf 实测，`taskset -c 0`）
`full` = `mulg`（2 fwd + 1 inv，长度 lm ≥ 2·coeffs）；
`cyc` = `cyc_mul_fixed`（1 fwd + 1 inv，长度 L = 64·mc/k，mc ≈ n，b 的谱已预先建好）。

| n（limb） | full（k ins/call） | cyc（k ins/call） | cyc/full | **MP 最小成本 = 3×cyc** | **MP/full** |
|---|---|---|---|---|---|
| 300 | 241.5 | 71.2 | 0.295 | 213.5 | **0.88×** |
| 2000 | 1526.4 | 654.7 | 0.429 | 1964.1 | **1.29×** |
| **4864**（= lri04 的 BZ 块长） | **4830.4** | **2143.7** | 0.444 | 6431.1 | **1.331×** |
| 12000 | 15470.6 | 6793.9 | 0.439 | 20381.7 | **1.317×** |
| **33792**（= lri00 的 BZ 块长） | **51968.3** | **24594.1** | 0.473 | 73782.4 | **1.420×** |

**为什么 MP 的最小成本是 3×cyc**：要分离高半段必须同时拿到 cyclic 与 negacyclic 两个折叠量
（`c_{j+n} = (cyc_j − neg_j)/2`）。negacyclic 需要按 `ω^j`（`ω^n = -1`）对 digit 加权 →
输入变成复数 → 那次卷积的代价约为实数的 2 倍。所以
`MP = 1×(实 cyc, 2 变换) + 1×(复 cyc, ≈4 变换等价) ≈ 3×cyc`。

#### 判定
**在 fm_mul 真正工作的块尺寸上（4864 / 33792），middle product 比 full product 贵 33% / 42%。**
lead 的门禁是"省 ≥20%"，实测是 **−33% ~ −42%（反向）** → **C3b 停手，阶段 2 接线不做。**

#### 为什么理论上也翻不了盘
`cyc/full → (2·T(n)) / (3·T(2n)) ≈ 0.31` 才能让 `3×cyc ≈ 0.93×full`（勉强打平）。
但实测 `cyc/full = 0.44~0.47`，比理论差，原因是：
1. **档位量化**：环形长度 L 并不是 full 的 lm 的一半（例如 n=4864 时 L=8192 而 full 的 lm 更大一档），
   省不到理想的 2 倍；
2. 环形路径还有 O(n) 的 split / `cyc_fold` / `reduce_mod_bm1` 开销；
3. negacyclic 的 2 倍复数代价是结构性的，无法绕过。

即：**"middle product 省一半" 这个账面在 double-FFT + 我们的档位体系下不成立**
（这是同一份 roadmap 账本的第三次证伪：C2 档位、C3a 折叠、C3b middle product）。

**harness 保留**：`work/bench_mp.cpp`（`./bin/bmp <n> <reps> full|cyc|check`），
以后任何"半份乘积"类的想法都可以先用它 30 分钟内证伪/证实。

'''
s = s[:j] + TEST + s[j:]

# ---- 首屏排序表再次更新 ----
k = s.index("## 0. 先给结论")
m = s.index("---\n\n## 1. C1")
NEW0 = r'''## 0. 先给结论（2026-12-05 03:xx 最终版：**四个候选全部实测/数学关闭**）

| # | 候选 | 预期 | 实测结论 | 状态 |
|---|---|---|---|---|
| ~~1~~ | ~~C3b `fm_*` middle product~~ | 原估 −10~−17% | **+33% ~ +42%（更贵）** | **关闭**（§3.5） |
| ~~2~~ | ~~C1 全局 re/im~~ | 原估 −13.3% | **−4.9%**（低于 5% 门槛） | 关闭（§1.5） |
| ~~3~~ | ~~C3a 半输出 IDFT~~ | 原估 −3~−5% | **数学不成立**（误差 O(1)） | 关闭（§2） |
| ~~4~~ | ~~C2 纯 2 幂档~~ | 原估 ? | **+10.9~+20.7%** | 关闭（§4） |

**结论：DIV_HEX 的四个"省乘法/省点数"方向全部关闭，交付停在 v4。**
根因是同一个：**这份 roadmap（`ROADMAP_HEX_DIV_LIMIT.md`）的账本是在"每次乘法都算 full"的旧基线上写的**，
而我们的 v4 已经把除法链里 46~61% 的 FFT 工作量做成了环形（半长）——
两个"半份乘积"的免费午餐（折叠、middle product）在我们的档位体系下都不成立。

**还能做的只剩"把每点做快"（C1 全迁移，−4.9%，20–30 h）或换变换引擎（见 §6）**，
两者都是 20 h 量级、收益 ≤5%，请权衡。

'''
s = s[:k] + NEW0 + s[m:]

# ---- 第 6 节重写：下次从哪继续 ----
q = s.index("## 6. 一句话给明早")
s = s[:q] + r'''## 6. 下次从哪继续（若还要攻）

### 已经彻底封死的（别再投入）
- C2（纯 2 幂档）：+10.9~20.7%
- C3a（折叠 + 半长 IDFT）：数学不成立（连续半段输出必须两个半长变换）
- C3b（middle product）：实测 +33~42%（`bench_mp.cpp`，n=4864/33792）
- C1（全局 re/im）：−4.9%，30 函数重写，风险不划算

### 唯一还有 5% 量级空间的两条（都需要 20h+，收益 ≤5%）
1. **C1 全迁移**（−4.9%，实测依据充分、无精度风险，但 32 函数 + 混合 radix/pointwise 推导）。
2. **换变换引擎：3-prime NTT**（Ausp3x 的库里就有 `ntt3Cyclic`/`ntt64Cyclic`，我们完全没有）。
   动机：我们的 FFT 每点在混合 3/5 档比他慢 22–27%，而 NTT 的每点运算更简单
   （32-bit 模乘，无精度预算约束 → 可以取更大的 k → 更少的 digit），
   代价是 3 个模数 + CRT 的组合开销。**这是一条全新的、没试过的路**，
   也是最可能解释"他每点为什么快"的方向。评估方法同 C3b：先写独立原语 + `perf instructions` 对拍。

### 建议
如果只剩今晚这类 4 小时窗口：**不要再碰"省乘法"类想法**（已被证伪三次）；
要么投 20–30 h 做 C1，要么先用上述 harness 方法评估 NTT 引擎（先做 n=4864/33792 的单次乘法对拍，
2–3 h 就能知道 NTT 是否比现有 FFT 便宜 ≥15%）。

**v4 是唯一交付，`deliver/DIV_HEX_v4.cpp` 本轮未改动。**
'''
open(p, "w", encoding="utf-8").write(s)
print("candidates updated (C3b stage-1 + final ranking)")
