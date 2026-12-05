# DIV_DEC 算法层测量：估商回退率（2026-12-05 夜）

**方法**：从 `src/DIV_DEC_orig.cpp` 复制出独立插桩版 `src/div_instr.cpp`（不碰 `deliver/DIV_DEC.cpp`，
也不碰 `absSubMul1` 内核），在 `absDivBasicCore` 的外层循环和 `absDivRem` 的分派处加计数器，
退出时用 `DivStats` 析构函数打到 stderr。原始输出逐字节 AC 全部通过。

## 1. r_nearly_zero_01（绑定点）
```
DIVSTAT calls=3993 basic=409 basic16=2604 newton=473 mu=0
        | iter=267086 sub=267086 retry=1113 d3=93616 hi_ge=27
        | maxlen1=250 maxlen2=248 avglen1=166.8 avglen2=84.4
```
| 指标 | 值 | 解读 |
|---|---|---|
| `absDivRem` 调用 | 3993 | 每个测试用例一次除法 |
| 分派：basic<false> / basic<true> / Newton / mu | 409 / **2604** / 473 / 0 | PADDED 向量化版占 basic 的 **86.4%** |
| 外层迭代总数 | **267,086** | = Σ(quot_len)，每轮产出 1 个商 limb |
| `absSubMul1` 调用总数 | **267,086** | **恰好 1:1**，没有多余的乘减 |
| **估商回退（`while (bf)`）** | **1,113** | **回退率 0.417%** |
| Knuth D3 预修正（`qh--`） | 93,616 | 占迭代 **35.0%**，但**不调用乘法**（只 `qh--; rhat += d`） |
| `high1 >= divisor_high`（qhat=BASE-1 快路） | 27 | 可忽略 |
| 平均/最大长度（base-1e4 limb） | 166.8/250（除数 84.4/248） | 约 665 位十进制 |

## 2. 对照 burnikel_ziegler_bound
```
BZ_00: iter=50999 sub=50999 retry=124  d3=0      hi_ge=4092  → 回退率 0.243%
BZ_01: iter=17925 sub=17925 retry=14   d3=0      hi_ge=469   → 回退率 0.078%
```
BZ 系列完全不走 Knuth D3（`d3=0`），走的是 `high1 >= divisor_high` 的 qhat=BASE-1 快路（8.0% / 2.6%），
回退率同样 <0.25%。

## 3. 结论（按判据）
**估商回退率 0.08% – 0.42%，远低于 3% 的门槛 → 算法层没有浪费，不做"更好的估商"改动。**
两次乘法的浪费上界 = 0.417% × (58.6% 的时间) ≈ **0.24% 总时间**，即使把回退降到 0 也只能省这么多。

`absSubMul1` 的 58.6% 是**结构性成本**：每个商 limb 恰好一次乘减（`sub == iter` 精确相等），
r_nearly_zero 的 267k 次迭代 × ~266 cyc ≈ 71M cycles。要降它只能改内核（mulhex 在做），
或换算法（Newton/mu 在 len2 更大/ratio 更大时才启用）。

## 4. 参考数据（未插桩的 `bin/divdec_orig`）
| case | cycles | instructions | IPC | 峰值 RSS |
|---|---|---|---|---|
| r_nearly_zero_01 | **121.30M** | 231.54M | **1.91** | 12.7 MB |
| burnikel_ziegler_bound_00 | 96.66M | 243.70M | 2.52 | — |
| 全 27 例 AC | **27/27 逐字节** | | | |

（lead 说的 132M 与本次 121.30M 的差异是 VM 噪声/`taskset -c 0` 的 3 rep 取最小；量级一致。）

## 5. 纪律确认
- 测量前 `pkill -9 -f 'bin/div_instr'`、`rm -f bin/div_instr`、`-march=znver3` ✓
- **未修改** `deliver/DIV_HEX_v4.cpp`、`deliver/DIV_DEC.cpp`，也未改 `absSubMul1`（mulhex 的内核）✓
- 插桩只在 `src/div_instr.cpp`（独立副本），可直接删除
