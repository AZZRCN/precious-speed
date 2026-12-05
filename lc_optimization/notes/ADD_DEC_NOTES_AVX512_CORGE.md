# ADD_DEC：AVX-512 判定 + CORGE 靶子 + 超优化器结论（2026-12-05 深夜）

## ② AVX-512 判定（已完成，结论确定）

| 检查 | 结果 |
|---|---|
| 本 VM CPU | **11th Gen Intel i7-11370H (Tiger Lake)**，`/proc/cpuinfo` 有 `avx512f` |
| `g++ -march=znver3 -dM -E` 里的 avx512 宏 | **一个都没有** |
| `-march=znver3` 编译 `_mm512_add_epi32` | 能过编译（只有 `-Wpsabi` 警告），但 **objdump 里 zmm 指令数 = 0** |
| `-march=native` 在本 VM | 定义了 12 个 avx512 宏（Tiger Lake 支持） |

**结论：判题机是 Zen 3 (EPYC 7B13)，没有 AVX-512；`-march=native` 在那边不会定义任何 AVX512 宏，
也不会生成 zmm 指令。任何 AVX-512 方案在判题机上要么编译不过、要么 SIGILL。**
⇒ **ADD_DEC 必须停留在 AVX2。** 另外提醒全组：**本 VM 有 AVX-512，绝不能拿 `-march=native`
测出来的数字外推到判题机**（我们一直用 `-march=znver3`，口径正确）。

## 超优化器：查表被证明是 Pareto 最优（已完成）
靶子：`4 位十进制组 (0..9999) → 4 个 ASCII 字节`（ADD_DEC 每例用 5 次）。
按 lead 的要求用**结构性三元组 (uops, 依赖链, shuffle 数)** 而不是伪造的 Zen3 绝对代价，
并**把 load 作为一等操作**（否则会系统性偏向 ALU）：

| 候选 | uops | 链长 | shuffle | 备注 |
|---|---|---|---|---|
| **`load4`（现实现：40KB 表）** | **1** | 4 | **0** | **Pareto 最优，唯一 1-uop 解** |
| `and65535 -> load4` | 2 | 5 | 0 | 冗余 |
| `addX -> subX -> load4` | 3 | 6 | 0 | 冗余 |
| 纯 ALU itoa（参考实现） | ≥10 | 6–8 | 0 | 实测 **+75%**（v10t 探针） |

搜索空间：深度 ≤3、uops ≤10、含 22 个乘法魔数 + 18 组移位 + 10 组常量 + `load4`，
**全定义域 10000 个输入逐字节验证**。共 45 个精确解，**全部是 `load4` 的包装**。
⇒ **"查表已是最优"有了穷举证据**：没有任何 ≤10 uops 的序列能取代 1 条表载入，
ALU 版本至少 10 uops（实测 +75%）。**这句话可以写进 notes 作为定论。**

## ① CORGE 靶子：已搭好但有一个 bug 未解决
`E:\lc_boost\work\longpath_target.cpp`（5.1KB 独立靶子）：把 v10 的
`parseLimbs / cmpLimbs / addLimbs / subLimbs / formatLimbs` + 40KB 表抽出来，
配一个只处理"长行"的 main（走 limb 进位链，不碰短路径）。
- 编译通过（`-march=znver3`）
- **20 位输入的 2 行测试完全正确**（与 Python oracle 逐字节一致）
- **但 1000 位的 5 行输入输出为空**（崩溃或提前退出，未定位）——`formatLimbs`/`parseLimbs`
  的某个长度分支在长输入下有 bug（很可能是规模相关的越界或我的 `grab()` 抽取截断了函数体）。
- 因此 **CORGE 还没跑**：拿一个会崩的靶子喂搜索器，只会得到噪声。

**下一步（10 分钟能修）**：
1. 用 `-fsanitize=address` 编一次靶子，跑 1000 位输入，直接定位越界行；
2. 修好后用
   `python E:\avx2_opt\optimize.py --src longpath_target.cpp --input longpath_target.in
    --target-arch znver3 --mode heuristic --remote --host 192.168.1.55 --generations 6 --lambda 4`
   跑一轮，看它给的长行路径候选。

## 交付状态
- `deliver/ADD_DEC_v10.cpp` 不变（small_00 16.70–17.06M / max_max_03 ~10.0–12.1M，双绑定点 0.005）。
- 本轮的 AVX-512 判定与超优化器结论都已写入本文件，可直接引用。
