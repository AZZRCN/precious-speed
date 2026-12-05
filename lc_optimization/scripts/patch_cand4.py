import sys
p = r"E:\lc_boost\DIVHEX_CANDIDATES.md"
s = open(p, encoding="utf-8").read()

i = s.index("## 6. 下次从哪继续")
NEW = r'''## 6. 下次从哪继续（若还要攻）

### 已经彻底封死的（别再投入）
- C2（纯 2 幂档）：+10.9~20.7%
- C3a（折叠 + 半长 IDFT）：数学不成立（连续半段输出必须两个半长变换）
- C3b（middle product）：实测 +33~42%（`bench_mp.cpp`，n=4864/33792）
- C1（全局 re/im）：−4.9%，32 函数重写，风险不划算
- **NTT 引擎**：见下面的位密度核算，估算也是负的（先算清楚再决定要不要花 2–3 h 做原语验证）

### 为什么"换 NTT 引擎"大概率也不行（先做纸面核算，省一次 20 h 的坑）
Ausp3x 的库里有 3-prime NTT（`ntt3Cyclic`）和 Goldilocks NTT（`ntt64Cyclic`），他只在 FFT 精度不够时回退。
按**每 ymm 向量能装多少"有效位"**核算（这是 FFT/NTT 类引擎的第一性比较）：

| 引擎 | 每个 256-bit 向量装的有效位 | 说明 |
|---|---|---|
| **我们的 double FFT** | **56 bit** | 4 doubles × k=14 bit/double（`pick_k` 在 lm≈2^17 时取 14） |
| 3-prime NTT（32-bit 素数，16-bit pieces） | 128 / 3 = **42.7 bit** | 8 lanes × 16 bit，但要跑 3 个素数 |
| Goldilocks NTT（64-bit 素数，32-bit pieces） | **128 bit**（4 lanes × 32 bit） | 单素数，但 AVX2 没有 64×64 乘法，要拆成 32-bit 部分积（≈8 uop/lane） |

- 3-prime NTT 的位密度比我们**低 24%**，还要额外付 CRT 组合 → 负。
- Goldilocks 位密度高 2.3 倍，但每 lane 的模乘要 ~8 uop（AVX2 无 64×64），
  折算每 bit 成本约为我们的 **3.5 倍** → 也负。

→ **NTT 不是答案**（Ausp3x 把它当回退路径而不是主路径，也印证了这一点）。
若仍想验证，用 `bench_bf.cpp` 的同一套方法：写一个 radix-4 Montgomery NTT 蝶形，
`perf instructions` 量"每点每级"成本，和我们 bf2Fwd 的 **4.39 ins/复数/级** 对比，2–3 h 能出结论。

### 那 5.7% 的差距到底在哪
把已知数据摊开（lri00，instructions）：
- 蝶形 53.1%（实测），每点每级 4.39 ins；
- 我们的蝶形在**混合 radix-3/5 档**每点比 Ausp3x 慢 22–27%（乘法微基准实测），
  纯 2 幂档反而快 4%；
- 而混合档不能关（C2 实测 +10.9~20.7%）。

**所以剩下的差距本质上就是"混合 radix 蝶形的每点效率"，而唯一被实测证明能改善它的手段
（全局 re/im，−9.22%/蝶形）折算到整机只有 −4.9%。** 这就是 v4 之后的天花板。

### 建议（给早上）
1. **推荐：DIV_HEX 停在 v4。** 它是三重验证过的状态（28 点 + 六组稳健性 + 两个对抗族），
   相对 Ausp3x 的 judge 口径差距 ~5.7%（cycles 口径，噪声大）/ 每点 instructions 差 ~20%。
2. 若一定要再投：只投 **C1 全迁移**（唯一有实测正收益且无精度风险的：−4.9%，20–30 h），
   并且先用 `work/bench_bf.cpp` 的 VER=0/1 确认目标平台的每点收益仍然 ≥9%（换机器/换编译器可能变）。
3. **不要再碰"省乘法/省点数"类想法**——本轮已连续证伪 C2、C3a、C3b 三个，
   根因都是同一份旧 roadmap 账本（它假设"每次乘法都算 full"，而 v4 已经把 46–61% 的 FFT 工作量做成环形了）。

### 本轮新增可复用资产
| 文件 | 用途 |
|---|---|
| `work/bench_bf.cpp` + `bench_bf_run.py` | 蝶形/点乘布局对比（`-DVER=0/1/2`，`SELFCHK=1` 逐位自检） |
| `work/bench_mp.cpp`（VM `bin/bmp`） | "半份乘积"类想法的 30 分钟证伪器：`./bin/bmp <n> <reps> full|cyc|check`，含朴素整数参考对拍 |
| `work/check_fold2.py` | 折叠/半输出类算法的数值证伪器（与 naive 卷积对拍） |

**v4 是唯一交付，`deliver/DIV_HEX_v4.cpp` 本轮未改动（md5 `b6c69e43720108facbd0bf13fb9157f6`）。**
'''
s = s[:i] + NEW
open(p, "w", encoding="utf-8").write(s)
print("section 6 rewritten")
