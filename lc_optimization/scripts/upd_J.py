p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
add = """
## J. 测量环境的三条硬约束（2026-12-05 03:30，全部实测）
1. **本 VM 的 3 个 vCPU 不提供并行吞吐**：`work/par_scale.cpp` 最小测试——同一份纯 CPU 工作量，2 线程跑在 cpu0/cpu1 与 1 线程跑 cpu0 墙钟相同（0.98×）；2 线程挤 cpu0 才是 2×。⇒ **多线程在本环境无法评估**，MT 版代码（`MT=2/3`，28/28 AC）只能拿到真核机器上复测。
2. **频率校准**：93.17M cycles / 21.87 ms ≈ **4.26 GHz**（i7-11370H 单核 boost）。之前用 3.3GHz 换算偏保守。judge 的 0.028 与我们的 cycles 自洽，**不存在"judge 比 VM 慢"的隐藏损失**。
3. **静态 .bss ≠ 运行时成本**：DIV_HEX 有 358 MiB `.bss`，但 MaxRSS 仅 42.9 MiB、缺页 482、全部 mmap/madvise 0.43ms ⇒ **启动总成本 1.3ms（5.6%）**。惰性触页让未用部分零成本。**不要为 .bss 大小做优化**。

**通用铁律（再次确认）**：任何 cycles 数字在使用前必须 `pkill -9 -f 'lc/bin/'` 清残留，本轮两次血的教训（MUL_DEC 基线错 2.1×、DIV_HEX 启动成本误判 40ms→1.3ms）。

"""
s = s.replace("## A. 当前状态（每轮更新）", add + "## A. 当前状态（每轮更新）")
open(p, "w", encoding="utf-8").write(s)
print("ok")
