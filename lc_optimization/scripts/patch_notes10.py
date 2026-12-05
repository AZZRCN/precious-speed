import sys
sys.path.insert(0, r"E:\lc_boost\work")
p = r"E:\lc_boost\DIVHEX_NOTES.md"
s = open(p, encoding="utf-8").read()
i = s.index("## 10. 还没做的第 3 项")
j = s.index("## 11. 复现命令")
NEW = r'''## 10. FFT 内核换 re/im 分离布局 —— **已实现并证伪**（instructions +3.8%，彻底关掉）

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
理论上 32 → 24 uop / 8 复数（**−25%** 于蝶形）。但这会同时改 6 个函数 + 3 个混合 radix 顶层 +
`pointwise_mixed` 的共轭配对推导，且 `fft_ceil_tiers` 的 3/5 档位布局要重新推，
属于"重写 FFT"量级；在当前的指令收益预期（蝶形约占 30% → 整体 −7%）下值得做，但风险远高于本轮改动。

'''
s = s[:i] + NEW + s[j:]
open(p, "w", encoding="utf-8").write(s)
print("section 10 rewritten")
