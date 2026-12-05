p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
final = """
## H. 通宵研究终局（2026-12-05 03:00）
| 题 | 最终交付 | 干净基线 | 对手 | 优势 |
|---|---|---|---|---|
| ADD_HEX | `ADD_HEX_v31.cpp` | small_00 11.30M cyc（已到 I/O 地板，零计算探针同为 4ms） | 0.005 | **我们 0.004，榜一** |
| MUL_HEX | `MUL_HEX_v6b.cpp` | fk00 **48.49M**（原版 63.83M，-24.0%） | Ausp3x 59.44M | **快 18.4%** |
| DIV_HEX | `DIV_HEX_v4.cpp` | 28 点最大 243.1Mi（v3 253.3Mi，-4.0% 且消悬崖） | 0.028 | 待提交验证 |

**三份交付的验证强度**：ADD 24/24 + 管道 + 7 组对抗 + Python oracle 四路；MUL 23/23 + 管道 + 6 组对抗；DIV 28/28 + 管道 + 84 case × 3 二进制 + 全 F 族 + dyadic worst。

**通宵证伪的七条方向**（都带实测或可证依据）：
1. radix-8（任何层）：64KB 工作集时 -3.6%，8MB 绑定点 +4~9%（内存墙）
2. 局部 re/im：+3.8%（interleaved 的广播一次喂两结果、不需合回）
3. 全局 re/im（DIV）：蝶形仅 -9.22%、整机 -4.9%（-O2 固定开销稀释）
4. 全局 re/im（MUL）：补齐机制后仍 +3.61%（流数 4→8，FFT 扫全数组不省流量）
5. C2 纯 2 幂档：+10.9~20.7%（混合档省点数，每点只便宜 12%）
6. C3a 半输出 IDFT：数学不成立（取任何连续半段都要两个 L/2 变换）
7. NTT：≈200M cycles（Zen3 无 IFMA，mulmod 走标量 mulx+Barrett）

**方法论沉淀**：① 测量前必 `pkill` 清残留进程（否则 cycles 虚高 4-10%）；② 源码 uop 账不可信，必须 `perf stat -e instructions` 动态实测；③ 单内核的收益必须放到全链验证（radix-8/re-im 都是局部 -32%、整体变正）；④ 每步都留逐位对拍护栏（`std::complex` 参考）。

**当前无 >5% 的候选**。若将来要再攻：DIV_HEX 的 C3b（HZ 转置 middle product，25-40h，-10~17%）是唯一剩下的真杠杆。

"""
s = s.replace("## A. 当前状态（每轮更新）", final + "## A. 当前状态（每轮更新）")
open(p, "w", encoding="utf-8").write(s)
print("ok")
