import sys
p = r"E:\lc_boost\DIVHEX_CANDIDATES.md"
s = open(p, encoding="utf-8").read()
old_start = s.index("### 数值检查（`work/check_fold.py`")
old_end = s.index("### 为什么必然不行")
NEW = """### 数值检查（`work/check_fold2.py`，n = 8/16/32，随机 a/b，实数卷积；成立的话误差应 ~1e-15）
`C = DFT(a)·DFT(b)`，要的是 `c[n..2n-1]`（后 half）：

| n (L=2n) | `fold = C[j]+C[j+n]` + 半长 IDFT | `fold = (-1)^j C[j]+C[j+n]` + 半长 IDFT | **合法剪枝**：两个半长 IDFT + 一级蝶形 |
|---|---|---|---|
| 8 (16) | **err 2.66** | **err 2.23** | hi **1.1e-15** / lo 4.4e-16 |
| 16 (32) | **err 2.93** | **err 1.69** | hi **7.1e-15** / lo 1.9e-15 |
| 32 (64) | **err 7.85** | **err 5.85** | hi **4.9e-14** / lo 1.5e-14 |

→ 前两种（roadmap 说的"折叠谱 + 半长 IDFT"）误差 **O(1)**，**结构性错误，不是数值噪声**。
→ 第三种（两个半长 IDFT + 一级蝶形）**精确到 1e-14**，但成本 `2·T(L/2) ≈ T(L)`，
  只省掉最后一级合并 ≈ `1/log2(L)`（L=2^17 时 ≈ **6%**）。
  折算到整机：逆变换占 `fm_*` 的 1/3、`fm_*` 占 lri00 的 20.7% 指令 → **≈ 0.4%**，远低于 2% 门禁。

"""
s = s[:old_start] + NEW + s[old_end:]
open(p, "w", encoding="utf-8").write(s)
print("proof table updated")
