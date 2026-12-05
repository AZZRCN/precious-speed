import sys
p = r"E:\lc_boost\DIVHEX_NOTES.md"
s = open(p, encoding="utf-8").read()

# 1) 首屏结论行
old = "> **re/im FFT：已实现并证伪（instructions +3.8%），不交付 v5，详见第 10 节。**"
new = ("> **re/im FFT：局部版已实现并证伪（instructions +3.8%）；**\n"
       "> **re/im 全局布局已评估并封存：32 函数/140 调用点、无安全中间态、且按 instructions 仍差 ~20%，"
       "收益不足以覆盖风险。交付版 = v4。**（详见第 10 节）")
assert old in s
s = s.replace(old, new, 1)

# 2) 把"阶段 A 不可能绿"提到显眼位置并加粗
old2 = """**另外一个逻辑上的问题**：lead 提的"阶段 A（只改 split/merge 写 re/im，蝶形仍 interleaved，进入时重排）"
在数学上**不可能让 instructions 下降**——它只是把数据搬成 re/im，再加一次重排回 interleaved，
蝶形的 shuffle 一个都没省，所以必然 +若干 %。按"任何阶段 instructions 不降就停"的纪律，
阶段 A 一定会被停掉，而真正有收益的只有 A+B+C 同时成立（没有安全的中间绿灯状态）。
因此这条线的风险不是"分三步可回退"，而是"一次性改 32 个函数，中间态全亏"。"""
new2 = """### ⚠️ 「阶段 A 不可能绿」——后来者请勿重蹈
任何"分阶段迁移到 re/im"的计划都有一个**逻辑陷阱**：
- **阶段 A**（只改 `split_b2`/`merge_b2` 写/读 re/im，蝶形仍 interleaved，进入时重排）
  只是把数据搬成 re/im，**再加一次重排换回 interleaved**；蝶形的 shuffle 一个都没省，
  所以 **instructions 必然上升**。按"任何阶段 instructions 不降就停"的纪律，**阶段 A 一定会被停掉**。
- 真正有收益的只有 **A+B+C 同时成立**（re/im 数组 + re/im 蝶形 + re/im 点乘），
  **不存在安全的中间绿灯状态**。
- 所以这条线的风险不是"分三步可回退"，而是"**一次性改 32 个函数，所有中间态全亏**"。
  如果将来真要做，正确做法是**编译期双路径**（`#ifdef DH_RI`，默认关闭，`mul_fft` 顶层切换），
  让 interleaved 版原样保留、随时可回退，而不是"分阶段替换"。"""
assert old2 in s
s = s.replace(old2, new2, 1)

# 3) 在文件末尾加"已证伪文件清单"
s = s.rstrip() + r"""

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
"""
open(p, "w", encoding="utf-8").write(s)
print("notes finalized")
