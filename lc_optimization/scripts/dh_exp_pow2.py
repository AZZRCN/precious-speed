import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, R

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v4.cpp", encoding="utf-8").read()

# --- 确认两处档位选择器 ---
assert "#ifdef V16_NOMIX" in BASE, "V16_NOMIX 开关应在 fft_ceil_tiers 里"
assert "const u32 cand[3]" in BASE or "u32 cand[3]" in BASE, "pick_cyclic 的 cand[] 应存在"

# NOMIX_ALL: 线性(fft_ceil_tiers) + 环形(pick_cyclic) 都只走纯 2 幂
nomix_all = BASE.replace(
    "        u32 cand[3] = { p, (p % 4 == 0) ? (p / 4 * 3) : 0, (p % 8 == 0) ? (p / 8 * 5) : 0 };",
    "        u32 cand[3] = { p, 0, 0 };   // FORCE_POW2: 关掉 3p/4 与 5p/8 混合档", 1)
assert nomix_all != BASE, "pick_cyclic cand 替换失败"

open(r"D:\lc_bench\dh_nomixL.cpp", "w", encoding="utf-8").write(BASE)          # 只靠 -DV16_NOMIX
open(r"D:\lc_bench\dh_nomixA.cpp", "w", encoding="utf-8").write(nomix_all)     # 两处都关

c = connect()
print("baseline v4:", build(c, BASE, "dh_v4b"))
print("nomixL(-DV16_NOMIX):", build(c, BASE, "dh_nomixL"))
print("nomixA(cand too):", build(c, nomix_all, "dh_nomixA"))
c.close()
