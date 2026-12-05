import sys
p = r"E:\lc_boost\DIVHEX_NOTES.md"
s = open(p, encoding="utf-8").read()
old = """**全局**改成 re/im 分离数组（`split_b2` 直接写 `re[]`/`im[]`、`pointwise*` 改成纯 4-lane 复乘、
`merge_b2` 从 re/im 读回），此时**没有拆分/合回**，布局税 = 0，复数乘 = 1 uop，
理论上 32 → 24 uop / 8 复数（**−25%** 于蝶形）。但这会同时改 6 个函数 + 3 个混合 radix 顶层 +
`pointwise_mixed` 的共轭配对推导，且 `fft_ceil_tiers` 的 3/5 档位布局要重新推，
属于"重写 FFT"量级；在当前的指令收益预期（蝶形约占 30% → 整体 −7%）下值得做，但风险远高于本轮改动。"""
new = """**全局**改成 re/im 分离数组（`split_b2` 直接写 `re[]`/`im[]`、`pointwise*` 改成纯 4-lane 复乘、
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

**另外一个逻辑上的问题**：lead 提的"阶段 A（只改 split/merge 写 re/im，蝶形仍 interleaved，进入时重排）"
在数学上**不可能让 instructions 下降**——它只是把数据搬成 re/im，再加一次重排回 interleaved，
蝶形的 shuffle 一个都没省，所以必然 +若干 %。按"任何阶段 instructions 不降就停"的纪律，
阶段 A 一定会被停掉，而真正有收益的只有 A+B+C 同时成立（没有安全的中间绿灯状态）。
因此这条线的风险不是"分三步可回退"，而是"一次性改 32 个函数，中间态全亏"。

**结论：按纪律停手，交付仍是 v4。** 若仍要做，建议单独立项：
用编译期双路径（`#ifdef DH_RI`，默认关闭）把 re/im 版和一维 interleaved 版并存，
只在 `mul_fft` 顶层切换，并以本轮第 12 节的六组稳健性扫描 + 28 点 AC 作为唯一验收门。"""
assert old in s
s = s.replace(old, new, 1)
open(p, "w", encoding="utf-8").write(s)
print("scope recorded in section 10.4")
