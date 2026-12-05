p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
add = """
## L. CORGE（avx2_opt）评估结论 —— 关闭（2026-12-05 11:20）
**实跑 1 次**：`writeTo` 形状靶子，28 个 mutator **全部 pattern 不匹配**，收益 **+0.00%**（callgrind Ir 门已打通：SSH key 装好，baseline Ir=154.7M）。
**deopt→re-opt 线路不可用**：唯一实现是定制 GCC（`xg++` + `gimple-to-cpp` Emitter），VM 上的 `/home/azzgr/gcc-work/build/gcc/xg++` 已删、本机无 `D:\\gcc modifield` 源码树。重建需 1-3h 且收益概率低。
**靶子全表**（为什么没有空间）：
| 靶子 | 份额 | 现状 | 结论 |
|---|---|---|---|
| absSubMul1 | 58.6% | 已手写 AVX2（magic 除法+SWAR+pext） | 否 |
| absAddMul1 | 5.63% | 已手写 AVX2 | 否 |
| absMul1 | 2.06% | 已手写 AVX2 | 否 |
| absDivRem | 9.76% | 选路+归一化+分派，非循环 | 否 |
| absDivBasicCore | 1.46% | 标量 Knuth 核 | 上限 0.44% |
| writeTo | 3.43% | — | 实测 +0.00% |
| FFT | 77-83% | 已 ymm 双复数 radix-4 | 否 |
**三类原因**：① 热点 66%+ 已是手写 AVX2/ymm；② 剩余份额 ≤3.4%；③ 实测 pattern 零命中。

"""
s = s.replace("## A. 当前状态（每轮更新）", add + "## A. 当前状态（每轮更新）")
open(p, "w", encoding="utf-8").write(s)
print("ok")
