p = r"E:\lc_boost\ADDHEX_PLAN.md"
s = open(p, encoding="utf-8").read()
s = s.replace("- **P2**：符号合并改无分支", "- **P2（已试，否决）**：v16 无分支符号合并（64 位路径版）：正确性 SAME，但 **15.80M vs 14.04M cycles（+12.5%）**，指令数几乎不变（19.64M vs 19.58M）。分支预测器处理得比 cmov 链好，连同之前 e2（u128 版）的失败，**无分支化在本题上两次被证伪**。原句保留作记录：\n  ~~- **P2**：符号合并改无分支~~")
open(p, "w", encoding="utf-8").write(s)
print("ok")
