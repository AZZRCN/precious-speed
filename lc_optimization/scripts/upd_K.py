p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
add = """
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

"""
s = s.replace("## A. 当前状态（每轮更新）", add + "## A. 当前状态（每轮更新）")
open(p, "w", encoding="utf-8").write(s)
print("ok")
